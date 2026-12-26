"""Delivery controls of the injection hook: total budget, pointer fallback, machine prompts, repeat suppression.

Every test runs a copy of the real hook against a synthetic memory folder in a temporary directory whose name has
Korean characters and a space. Nothing reads or writes the user's own memory, log or state.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
CLIENT_CAP = 10000          # Claude Code replaces hook context above this with a 2,000-character preview
TASK_NOTE = ("<task-notification>\n<task-id>a1b2c3</task-id>\n<status>completed</status>\n"
             "<summary>Agent finished: alpha beta gamma</summary>\n</task-notification>")


class InjectDeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "한글 project"
        self.hooks = self.root / ".claude" / "hooks"
        self.hooks.mkdir(parents=True)
        shutil.copyfile(KIT / ".claude/hooks/inject_memory.py", self.hooks / "inject_memory.py")
        self.mem = self.root / "memory"
        self.mem.mkdir()
        self.state = self.root / ".claude" / "state" / "inject"
        self.log = self.hooks / "_injection_log.txt"
        self.text = {}
        self.env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "PATHEXT", "TEMP", "TMP", "TMPDIR")
                    if k in os.environ}
        self.env.update(HOME=str(self.root), USERPROFILE=str(self.root), PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
                        HARNESS_MEMORY_DIR=str(self.mem), HARNESS_TEAM_DIR="off")

    # ── helpers ──────────────────────────────────────────────────────────────────────────────
    def memory(self, atoms, encoding="utf-8", **config):
        """atoms: (name, regex, score, body_chars). Bodies are distinct so a wrong body is noticed."""
        entries = []
        for name, regex, score, size in atoms:
            body = (f"# {name}\n" + f"{name}-본문 " * (size // (len(name) + 4) + 1))[:size]
            (self.mem / f"{name}.md").write_text(body, encoding="utf-8")
            self.text[name] = body
            entries.append({"name": name, "path": f"{name}.md", "regex": regex, "score": score,
                            "description": f"{name} 설명"})
        cfg = {"max_matches": 3, "max_atom_body": 6000}
        cfg.update(config)
        (self.mem / "_jit_manifest.json").write_text(json.dumps({"config": cfg, "atoms": entries}, ensure_ascii=False),
                                                     encoding=encoding)

    def run_hook(self, prompt=None, payload=None, extra_env=None):
        data = payload if payload is not None else {"hook_event_name": "UserPromptSubmit", "prompt": prompt}
        env = dict(self.env, **(extra_env or {}))
        p = subprocess.run([sys.executable, "-B", str(self.hooks / "inject_memory.py")],
                           input=json.dumps(data, ensure_ascii=False).encode("utf-8"),
                           capture_output=True, env=env, cwd=self.root, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
        out = p.stdout.decode("utf-8")
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""

    def ask(self, prompt, session="s-1", **kw):
        return self.run_hook(payload={"hook_event_name": "UserPromptSubmit", "prompt": prompt, "session_id": session}, **kw)

    @staticmethod
    def bodies(context):
        return re.findall(r"=== \[JIT Inject\] (\S+) \(role", context)

    # ── total budget ─────────────────────────────────────────────────────────────────────────
    def test_overflow_gives_every_atom_its_head_then_fills_by_score(self):
        self.memory([("alpha", "alpha", 90, 4000), ("beta", "alpha", 80, 4000), ("gamma", "alpha", 70, 4000)])
        ctx = self.run_hook("alpha 작업")
        self.assertLessEqual(len(ctx), 9000)
        self.assertLess(len(ctx), CLIENT_CAP)
        self.assertEqual(self.bodies(ctx), ["alpha", "beta", "gamma"])        # nobody is reduced to a path
        self.assertIn(self.text["alpha"], ctx)                                # the highest score arrives whole
        self.assertIn(self.text["beta"][:2000], ctx)                          # the next one gets what is left …
        self.assertNotIn(self.text["beta"], ctx)
        self.assertIn(self.text["gamma"][:1000], ctx)                         # … and the last keeps its guaranteed head
        self.assertIn("전체 4000자 가운데 앞 1000자만", ctx)
        self.assertIn(str(self.mem / "gamma.md"), ctx)                        # with the file to read for the rest
        self.assertNotIn("싣지 못한 규칙", ctx)
        self.assertGreater(len(ctx), 8700)                                    # the budget is used, not wasted

    def test_small_atoms_stay_whole_while_a_large_one_is_cut(self):
        self.memory([("alpha", "alpha", 90, 5000), ("beta", "alpha", 80, 5000), ("gamma", "alpha", 70, 500)])
        ctx = self.run_hook("alpha")
        self.assertEqual(self.bodies(ctx), ["alpha", "beta", "gamma"])
        self.assertIn(self.text["alpha"], ctx)
        self.assertIn(self.text["gamma"], ctx)
        self.assertNotIn(self.text["beta"], ctx)
        self.assertEqual(ctx.count("[...truncated]"), 1)
        self.assertLessEqual(len(ctx), 9000)

    def test_head_guarantee_off_means_whole_body_or_one_line(self):
        self.memory([("alpha", "alpha", 90, 4000), ("beta", "alpha", 80, 4000), ("gamma", "alpha", 70, 4000)],
                    overflow_head_chars=0)
        ctx = self.run_hook("alpha")
        self.assertEqual(self.bodies(ctx), ["alpha", "beta"])
        self.assertIn(self.text["beta"], ctx)
        self.assertIn("gamma — gamma 설명 (본문 4000자)", ctx)
        self.assertIn(str(self.mem / "gamma.md"), ctx)
        self.assertNotIn("gamma-본문", ctx)
        self.assertLessEqual(len(ctx), 9000)

    def test_too_many_matches_keep_score_order_bodies_first_then_lines(self):
        names = [f"atom{i}" for i in range(9)]
        self.memory([(n, "alpha", 90 - i, 3000) for i, n in enumerate(names)], max_matches=9)
        ctx = self.run_hook("alpha")
        self.assertLessEqual(len(ctx), 9000)
        got = self.bodies(ctx)
        lines = re.findall(r"^- (\S+) — ", ctx, re.M)
        self.assertEqual(got + lines, names)                                  # every match is present exactly once, in order
        self.assertGreaterEqual(len(got), 5)
        self.assertGreaterEqual(len(lines), 1)
        for n in got:
            self.assertIn(self.text[n][:1000], ctx)

    def test_scoped_dotted_terms(self):
        self.memory([("alpha", r"config\.json|v3\.8", 90, 300)])
        path = self.mem / "_jit_manifest.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["atoms"][0].update(intent_regex="fix", exclude_regex="skip")
        path.write_text(json.dumps(data), encoding="utf-8")
        for prompt in ("Please fix config.json", "fix v3.8.", "Skip. Fix config.json"):
            self.assertEqual(self.bodies(self.run_hook(prompt)), ["alpha"])
        for prompt in ("fix it. config.json", "fix it。config.json", "skip fix config.json"):
            self.assertEqual(self.run_hook(prompt), "")

    def test_under_budget_output_has_no_pointer_section(self):
        self.memory([("alpha", "alpha", 90, 800), ("beta", "alpha", 80, 800)])
        ctx = self.run_hook("alpha")
        self.assertEqual(self.bodies(ctx), ["alpha", "beta"])
        self.assertNotIn("싣지 못한 규칙", ctx)

    def test_budget_zero_restores_unbounded_output(self):
        self.memory([("alpha", "alpha", 90, 4000), ("beta", "alpha", 80, 4000), ("gamma", "alpha", 70, 4000)],
                    max_total_chars=0)
        ctx = self.run_hook("alpha")
        self.assertEqual(self.bodies(ctx), ["alpha", "beta", "gamma"])
        self.assertGreater(len(ctx), CLIENT_CAP)

    def test_tiny_budget_never_exceeds_itself(self):
        self.memory([("alpha", "alpha", 90, 4000), ("beta", "alpha", 80, 4000)], max_total_chars=600)
        ctx = self.run_hook("alpha")
        self.assertLessEqual(len(ctx), 600)
        self.assertEqual(self.bodies(ctx), [])
        self.assertIn("- alpha — ", ctx)

    def test_cut_body_says_so_and_names_the_file(self):
        self.memory([("alpha", "alpha", 90, 8000)])
        ctx = self.run_hook("alpha")
        self.assertIn("[...truncated]", ctx)
        self.assertIn("전체 8000자 가운데 앞 6000자만", ctx)
        self.assertIn(str(self.mem / "alpha.md"), ctx)

    def test_empty_atom_file_is_left_out_without_a_pointer(self):
        self.memory([("alpha", "alpha", 90, 300), ("beta", "alpha", 80, 300)])
        (self.mem / "alpha.md").write_text("  \n", encoding="utf-8")
        ctx = self.run_hook("alpha")
        self.assertEqual(self.bodies(ctx), ["beta"])
        self.assertNotIn("싣지 못한 규칙", ctx)

    def test_reserved_device_name_as_session_id_still_works(self):
        self.memory([("alpha", "alpha", 90, 300)], reinject_every=50)
        self.assertEqual([self.bodies(self.ask("alpha", session="NUL")) for _ in range(2)], [["alpha"], []])
        self.assertTrue((self.state / "s_NUL.json").is_file())

    def test_manifest_with_bom_is_read(self):
        self.memory([("alpha", "alpha", 90, 300)], encoding="utf-8-sig")
        self.assertEqual(self.bodies(self.run_hook("alpha")), ["alpha"])

    # ── a slightly wrong list must not silence everything ────────────────────────────────────
    def edit_manifest(self, change):
        path = self.mem / "_jit_manifest.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_one_malformed_entry_only_loses_itself(self):
        self.memory([("alpha", "alpha", 90, 300), ("beta", "alpha", 80, 300), ("gamma", "alpha", 70, 300)])

        def damage(data):
            del data["atoms"][0]["regex"]                          # no condition at all
            data["atoms"][1]["scores"] = {"worker": "high"}        # a word where a number belongs
        self.edit_manifest(damage)
        self.assertEqual(self.bodies(self.run_hook("alpha")), ["gamma"])

    def test_numbers_written_as_text_are_accepted_and_nonsense_falls_back(self):
        self.memory([("alpha", "alpha", 90, 300), ("beta", "alpha", 80, 300)], max_matches="1", max_atom_body="none")
        self.assertEqual(self.bodies(self.run_hook("alpha")), ["alpha"])

    def test_unreadable_list_is_reported_instead_of_silently_injecting_nothing(self):
        self.memory([("alpha", "alpha", 90, 300)])
        path = self.mem / "_jit_manifest.json"
        for raw in ('{"atoms": [}'.encode("utf-8"),                # broken JSON
                    '{"atoms": [], "설명": "한글"}'.encode("cp949"),  # saved in another encoding
                    '{"atoms": []}'.encode("utf-16"),
                    b'["not", "an", "object"]'):
            path.write_bytes(raw)
            ctx = self.run_hook("alpha")
            self.assertIn("주입 목록을 읽지 못해", ctx)
            self.assertIn(str(path), ctx)
            self.assertNotIn("한글", ctx.replace("한글 project", ""))  # the file's content is never echoed
            self.assertEqual(self.run_hook(TASK_NOTE), "")           # machine prompts stay silent
        path.unlink()
        self.assertEqual(self.run_hook("alpha"), "")                 # no list at all is a normal, quiet state

    # ── machine prompts ──────────────────────────────────────────────────────────────────────
    def test_background_task_notification_gets_nothing(self):
        self.memory([("alpha", "alpha|agent", 90, 300)])
        self.assertEqual(self.run_hook(TASK_NOTE), "")
        preamble = "[SYSTEM NOTIFICATION - NOT USER INPUT]\nThis is an automated background-task event.\n\n"
        self.assertEqual(self.run_hook(preamble + TASK_NOTE), "")
        self.assertFalse(self.log.exists())                                   # and it is not counted as an injection

    def test_person_quoting_a_notification_still_gets_rules(self):
        self.memory([("alpha", "alpha", 90, 300)])
        self.assertEqual(self.bodies(self.run_hook("이 알림이 왜 왔지? alpha\n" + TASK_NOTE)), ["alpha"])

    def test_skipping_can_be_switched_off(self):
        self.memory([("alpha", "alpha", 90, 300)], skip_machine_prompts=False)
        self.assertEqual(self.bodies(self.run_hook(TASK_NOTE)), ["alpha"])

    # ── repeat suppression ───────────────────────────────────────────────────────────────────
    def test_default_still_injects_on_every_prompt(self):
        self.memory([("alpha", "alpha", 90, 300)])
        self.assertEqual([self.bodies(self.ask("alpha")) for _ in range(3)], [["alpha"]] * 3)
        self.assertFalse(self.state.exists())

    def test_repeat_is_held_back_then_refreshed(self):
        self.memory([("alpha", "alpha", 90, 300)], reinject_every=3)
        seen = [self.bodies(self.ask("alpha")) for _ in range(5)]
        self.assertEqual(seen, [["alpha"], [], [], ["alpha"], []])
        self.assertEqual(self.bodies(self.ask("alpha", session="s-2")), ["alpha"])     # another session starts fresh
        self.assertEqual(self.bodies(self.run_hook("alpha")), ["alpha"])               # no session id: no suppression

    def test_held_back_atom_frees_its_slot_for_the_next_one(self):
        self.memory([("alpha", "alpha", 90, 300), ("beta", "alpha", 80, 300)], max_matches=1, reinject_every=10)
        self.assertEqual([self.bodies(self.ask("alpha")) for _ in range(3)], [["alpha"], ["beta"], []])

    def test_atom_cut_for_space_gets_its_whole_body_on_the_next_match(self):
        self.memory([("alpha", "alpha", 90, 5000), ("beta", "alpha", 80, 5000)], reinject_every=10)
        first, second, third = self.ask("alpha"), self.ask("alpha"), self.ask("alpha")
        self.assertEqual(self.bodies(first), ["alpha", "beta"])
        self.assertIn(self.text["alpha"], first)
        self.assertNotIn(self.text["beta"], first)                 # beta was cut to fit
        self.assertEqual(self.bodies(second), ["beta"])            # alpha is held back, so beta now arrives whole
        self.assertIn(self.text["beta"], second)
        self.assertEqual(third, "")

    def test_compaction_and_clear_reset_the_session(self):
        self.memory([("alpha", "alpha", 90, 300)], reinject_every=50)
        self.assertEqual(self.bodies(self.ask("alpha")), ["alpha"])
        self.assertEqual(self.ask("alpha"), "")
        for source, expected in (("startup", []), ("resume", []), ("compact", ["alpha"]), ("clear", ["alpha"])):
            out = self.run_hook(payload={"hook_event_name": "SessionStart", "source": source, "session_id": "s-1"})
            self.assertEqual(out, "")                                          # the reset itself prints nothing
            self.assertEqual(self.bodies(self.ask("alpha")), expected, source)

    def test_state_can_be_switched_off_by_environment(self):
        self.memory([("alpha", "alpha", 90, 300)], reinject_every=50)
        got = [self.bodies(self.ask("alpha", extra_env={"HARNESS_INJECT_STATE": "off"})) for _ in range(2)]
        self.assertEqual(got, [["alpha"], ["alpha"]])

    def test_state_cleanup_preserves_unrelated_json(self):
        self.memory([("alpha", "alpha", 90, 50)], reinject_every=20)
        self.state.mkdir(parents=True)
        for name in ("settings.json", "s_settings.json", "s_old.json"):
            path = self.state / name
            path.write_bytes(b'{"last": {}, "n": 2}' if name == "s_old.json" else b"{}")
            os.utime(path, (1e9, 1e9))
        self.ask("alpha")
        self.assertTrue((self.state / "settings.json").exists())
        self.assertTrue((self.state / "s_settings.json").exists())
        self.assertFalse((self.state / "s_old.json").exists())

    def test_damaged_state_file_is_treated_as_empty(self):
        self.memory([("alpha", "alpha", 90, 300)], reinject_every=50)
        self.state.mkdir(parents=True)
        for junk in (b"\xff\xfe not json", b"[]", b'{"n": "x", "last": 3}'):
            (self.state / "s_s-1.json").write_bytes(junk)
            self.assertEqual(self.bodies(self.ask("alpha")), ["alpha"])

    def test_unwritable_state_folder_does_not_stop_injection(self):
        self.memory([("alpha", "alpha", 90, 300)], reinject_every=50)
        blocker = self.root / "not-a-folder"
        blocker.write_text("x", encoding="utf-8")                 # a file where the state folder should be
        env = {"HARNESS_INJECT_STATE_DIR": str(blocker)}
        got = [self.bodies(self.ask("alpha", extra_env=env)) for _ in range(2)]
        self.assertEqual(got, [["alpha"], ["alpha"]])            # nothing can be remembered, so nothing is held back
        self.assertEqual(blocker.read_text(encoding="utf-8"), "x")

    def test_session_id_cannot_escape_the_state_folder(self):
        self.memory([("alpha", "alpha", 90, 300)], reinject_every=50)
        self.ask("alpha", session="..\\..\\..\\outside/../x")
        self.assertEqual([p.parent for p in self.root.rglob("*.json") if p.name != "_jit_manifest.json"], [self.state])

    def test_parallel_prompts_of_one_session_leave_valid_state(self):
        self.memory([("alpha", "alpha", 90, 300)], reinject_every=5)
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda _: self.ask("alpha"), range(16)))
        data = json.loads((self.state / "s_s-1.json").read_text(encoding="utf-8"))
        self.assertIsInstance(data["n"], int)
        self.assertEqual(list(self.state.glob("*.tmp")), [])

    # ── log ──────────────────────────────────────────────────────────────────────────────────
    def test_log_keeps_old_prefix_and_adds_what_was_replaced_or_held_back(self):
        self.memory([("alpha", "alpha", 90, 5000), ("beta", "alpha", 80, 5000), ("gamma", "gamma", 70, 200)],
                    reinject_every=10)
        self.ask("alpha | meta: {\"fake\":1}")          # a prompt that imitates the suffix must not confuse readers
        self.ask("alpha gamma")
        lines = self.log.read_text(encoding="utf-8").splitlines()
        old_reader = re.compile(r"^(\S+) \| hits: (.*?) \| prompt_head: ")     # tools/rule_report.py LINE_RE
        self.assertEqual([old_reader.match(x).group(2).split() for x in lines], [["alpha", "beta"], ["beta", "gamma"]])
        first, second = (json.loads(x.rsplit(" | meta: ", 1)[1]) for x in lines)
        self.assertEqual(first["part"], ["beta"])                  # cut for space on the first prompt
        self.assertLessEqual(first["out"], 9000)
        self.assertEqual(second["dup"], ["alpha"])                 # beta was only partly delivered, so it is not held back
        self.assertNotIn("part", second)
        self.assertEqual(second["sid"], "s-1")

    def test_log_holds_no_prompt_text_unless_asked(self):
        atoms = [("alpha", "alpha", 90, 200)]
        for value in (None, 0, -5, "many", False):          # default and unusable values keep the prompt out
            with self.subTest(value=value):
                self.log.unlink(missing_ok=True)
                self.memory(atoms, **({} if value is None else {"log_prompt_chars": value}))
                self.ask("alpha SECRET-TEXT")
                text = self.log.read_text(encoding="utf-8")
                self.assertNotIn("SECRET", text)
                self.assertNotIn("alpha SECRET", text)
                self.assertIn("| hits: alpha | prompt_head: ", text)
        self.log.unlink()
        self.memory(atoms, log_prompt_chars=12)
        self.ask("alpha SECRET-TEXT")
        text = self.log.read_text(encoding="utf-8")
        self.assertIn("prompt_head: alpha SECRET", text)
        self.assertNotIn("SECRET-", text)

    # ── rule menu (opt-in) ───────────────────────────────────────────────────────────────────
    def test_menu_is_off_by_default(self):
        self.memory([("alpha", "alpha", 90, 200), ("beta", "beta", 80, 200)])
        self.assertNotIn("beta", self.ask("alpha"))
        self.assertEqual(self.ask("nothing here"), "")

    def test_menu_lists_only_rules_without_a_body_and_respects_role(self):
        self.memory([("alpha", "alpha", 90, 200), ("beta", "beta", 80, 200), ("zero", "zero", 0, 200)], rule_menu_chars=2000)
        out = self.ask("alpha")
        self.assertIn("=== [JIT Inject] alpha", out)
        menu = out.split("규칙 차림표", 1)[1]
        self.assertIn("- beta — ", menu)
        self.assertIn("beta.md", menu)
        self.assertNotIn("- alpha — ", menu)
        self.assertNotIn("zero", menu)

    def test_menu_without_a_match_is_not_logged_as_an_injection(self):
        self.memory([("alpha", "alpha", 90, 200)], rule_menu_chars=2000)
        self.assertIn("- alpha — ", self.ask("nothing here"))
        self.assertFalse(self.log.exists())

    def test_menu_repeats_only_after_the_interval_and_after_compaction(self):
        self.memory([("alpha", "alpha", 90, 200)], rule_menu_chars=2000, reinject_every=3)
        shown = [bool(self.ask("nothing here")) for _ in range(5)]
        self.assertEqual(shown, [True, False, False, True, False])
        self.run_hook(payload={"hook_event_name": "SessionStart", "source": "compact", "session_id": "s-1"})
        self.assertIn("- alpha — ", self.ask("nothing here"))

    def test_menu_never_pushes_the_total_over_the_cap(self):
        atoms = [("alpha", "alpha", 99, 5000)] + [(f"rule{i:03}", f"zz{i}", 50, 50) for i in range(120)]
        self.memory(atoms, rule_menu_chars=50000)
        out = self.ask("alpha")
        self.assertLessEqual(len(out), 9000)
        self.assertIn("자리가 모자라", out)
        self.memory(atoms, rule_menu_chars=600)
        self.assertLessEqual(len(self.ask("nothing here")), 600)


if __name__ == "__main__":
    unittest.main()
