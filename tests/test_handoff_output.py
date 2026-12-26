import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class HandoffOutputTests(unittest.TestCase):
    def test_personal_gate_and_configured_team(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("COMPACT_HANDOFF_")}
        for team in ("", "team-root"):
            env["COMPACT_HANDOFF_TEAM_REPO"] = team
            if not team:
                del env["COMPACT_HANDOFF_TEAM_REPO"]
            with patch.dict(os.environ, env, clear=True):
                hook = runpy.run_path(str(ROOT / ".claude/hooks/compact_handoff.py"))
                steps = hook["handoff_steps"]("session")
                self.assertNotIn("<회사 저장소>", steps)
                self.assertEqual("handoff_note.py" in steps, bool(team))
                self.assertIn("done --session", steps)

    def test_transcript_utf8_without_utf8_environment(self):
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "기록.jsonl"
            path.write_text(json.dumps({"type": "user", "message": {"content": "문장 🚀"}}), encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(ROOT / ".claude/skills/session-recovery/extract_transcript.py"),
                                     str(path), "user"], env=env, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("문장 🚀", result.stdout.decode("utf-8"))
