"""The audit must count what reached the model, from synthetic session records only; it never prints prompt or rule text."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools/delivery_audit.py"


def block(name, body="SECRET_RULE_BODY"):
    return f"\n\n=== [JIT Inject] {name} (role worker, score 90) ===\n\n{body}\n\n=== /end {name} ===\n"


class DeliveryAuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name) / "한글 projects"
        self.proj = self.base / "C--some-project"
        self.proj.mkdir(parents=True)
        self.lines = []
        self.now = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + ".000Z"
        self.env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "PATHEXT", "TEMP", "TMP", "TMPDIR")
                    if k in os.environ}
        self.env.update(HOME=str(self.base), USERPROFILE=str(self.base), PYTHONUTF8="1", PYTHONIOENCODING="utf-8")

    def add(self, attachment, timestamp=None):
        self.lines.append(json.dumps({"type": "attachment", "attachment": attachment,
                                      "timestamp": timestamp or self.now}, ensure_ascii=False))

    def injected(self, text, event="UserPromptSubmit"):
        self.add({"type": "hook_additional_context", "hookEvent": event, "content": [text]})

    def over_cap(self, full_text, keep_file=True, name="hook-1-UserPromptSubmit-x-additionalContext.txt"):
        saved = self.proj / "tool-results" / name
        saved.parent.mkdir(exist_ok=True)
        if keep_file:
            saved.write_text(full_text, encoding="utf-8")
        preview = full_text[:2000]
        self.injected(f"<persisted-output>\nOutput too large (12KB). Full output saved to: {saved}\n\n"
                      f"Preview (first 2KB):\n{preview}\n...\n</persisted-output>")

    def audit(self, *args, expect=0):
        (self.proj / "session.jsonl").write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        p = subprocess.run([sys.executable, "-B", str(TOOL), "--projects-dir", str(self.base), *args],
                           capture_output=True, env=self.env, timeout=30)
        out = p.stdout.decode("utf-8")
        self.assertEqual(p.returncode, expect, out + p.stderr.decode("utf-8", "replace"))
        self.assertNotIn("SECRET_RULE_BODY", out)
        self.assertNotIn("PRIVATE_PROMPT", out)
        return out

    def test_counts_whole_bodies_and_what_a_preview_dropped(self):
        self.lines.append(json.dumps({"type": "user", "message": {"content": "PRIVATE_PROMPT"}, "timestamp": self.now}))
        self.injected(block("alpha") + block("beta"))
        self.over_cap(block("alpha", "가" * 1200) + block("beta", "나" * 5000) + block("gamma", "다" * 5000))
        data = json.loads(self.audit("--json"))
        self.assertEqual((data["events"], data["over_cap"], data["unreadable"]), (2, 1, 0))
        self.assertEqual(data["selected"], {"alpha": 2, "beta": 2, "gamma": 1})
        self.assertEqual(data["delivered"], {"alpha": 2, "beta": 1})          # beta is cut mid-body, gamma never shown
        text = self.audit()
        self.assertIn("미리보기로 바뀜 1회 (50%)", text)
        self.assertIn("전달 안 됨 2개 (40%)", text)
        self.assertIn("❌", text)

    def test_all_delivered_reports_no_loss(self):
        self.injected(block("alpha"))
        text = self.audit()
        self.assertIn("미리보기로 바뀜 0회 (0%)", text)
        self.assertNotIn("❌", text)

    def test_preview_whose_saved_file_is_gone_is_counted_but_not_guessed(self):
        self.over_cap(block("alpha", "가" * 6000) + block("beta", "나" * 6000), keep_file=False)
        data = json.loads(self.audit("--json"))
        self.assertEqual((data["events"], data["over_cap"], data["unreadable"]), (1, 1, 1))
        self.assertEqual(data["selected"], {})

    def test_other_hooks_and_other_events_are_not_counted(self):
        self.injected("=== [JIT] 관련 팀 원칙 3건 ===\n- 다른 훅의 출력")            # another hook's context
        self.injected(block("alpha"), event="SessionStart")                       # not a prompt injection
        self.over_cap("다른 훅이 낸 긴 출력 " * 900)                                # persisted, but not this hook's
        data = json.loads(self.audit("--json"))
        self.assertEqual((data["events"], data["over_cap"]), (0, 0))

    def test_old_records_and_subagent_logs_are_left_out(self):
        self.add({"type": "hook_additional_context", "hookEvent": "UserPromptSubmit", "content": [block("old")]},
                 timestamp="2020-01-01T00:00:00.000Z")
        sub = self.proj / "sess" / "subagents"
        sub.mkdir(parents=True)
        (sub / "agent.jsonl").write_text(json.dumps({"type": "attachment", "timestamp": self.now, "attachment": {
            "type": "hook_additional_context", "hookEvent": "UserPromptSubmit", "content": [block("sub")]}}), encoding="utf-8")
        self.injected(block("alpha"))
        self.assertEqual(json.loads(self.audit("--json"))["selected"], {"alpha": 1})

    def test_session_start_timeouts_and_slow_hooks_are_named(self):
        for ms in (6000, 6100, 6050):
            self.add({"type": "hook_cancelled", "hookEvent": "SessionStart", "timedOut": True, "durationMs": ms,
                      "command": "bash ${CLAUDE_PLUGIN_ROOT}/hooks/slow-context.sh"})
        self.add({"type": "hook_success", "hookEvent": "SessionStart", "durationMs": 400,
                  "command": "python .claude/hooks/role_line.py"})
        self.injected(block("alpha"))
        data = json.loads(self.audit("--json"))
        self.assertEqual(data["session_start_timeouts"], {"slow-context.sh": 3})
        self.assertEqual(data["session_start_median_ms"]["role_line.py"], 400)
        self.assertIn("시간 초과로 끊김 3회", self.audit())

    def test_persisted_path_must_stay_in_session_project(self):
        other = self.base / "other.txt"
        other.write_text(block("outside"), encoding="utf-8")
        self.injected(f"<persisted-output>\nFull output saved to: {other}\n"
                      f"Preview (first 2KB):\n{block('alpha')}")
        result = json.loads(self.audit("--json"))
        self.assertEqual(result["unreadable"], 1)
        self.assertEqual(result["selected"], {})

    def test_unrecognized_command_is_not_printed(self):
        self.add({"type": "hook_cancelled", "hookEvent": "SessionStart", "timedOut": True,
                  "command": "echo PRIVATE_PROMPT"})
        self.assertEqual(json.loads(self.audit("--json"))["session_start_timeouts"], {"?": 1})

    def test_damaged_lines_do_not_stop_the_scan(self):
        self.lines.append('{"attachment": {"type": "hook_additional_context"')      # cut-off line
        self.lines.append('"hook_ just a string"')
        self.injected(block("alpha"))
        self.assertEqual(json.loads(self.audit("--json"))["selected"], {"alpha": 1})

    def test_missing_folder_and_empty_window_exit_2(self):
        p = subprocess.run([sys.executable, "-B", str(TOOL), "--projects-dir", str(self.base / "none")],
                           capture_output=True, env=self.env, timeout=30)
        self.assertEqual(p.returncode, 2)
        self.lines.clear()
        old = self.proj / "session.jsonl"
        old.write_text("{}\n", encoding="utf-8")
        os.utime(old, (time.time() - 90 * 86400,) * 2)
        p = subprocess.run([sys.executable, "-B", str(TOOL), "--projects-dir", str(self.base), "--days", "7"],
                           capture_output=True, env=self.env, timeout=30)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
