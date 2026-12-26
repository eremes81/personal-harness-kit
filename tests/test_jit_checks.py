import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class JitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.mem = Path(tmp.name)
        self.env = dict(os.environ, HARNESS_MEMORY_DIR=tmp.name, HARNESS_TEAM_DIR="off",
                        HARNESS_INJECTION_LOG="off", HOME=tmp.name, USERPROFILE=tmp.name)
        self.atoms = [{"name": n, "path": n + ".md", "regex": ".", "score": 80}
                      for n in ("history", "collab_rules")]
        for a in self.atoms:
            (self.mem / a["path"]).write_bytes(b"rule")

    def check(self, expected, **config):
        (self.mem / "_jit_manifest.json").write_text(
            json.dumps(dict(atoms=self.atoms, config=config)), encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(ROOT / "tools/jit_check.py")],
                                env=self.env, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        self.assertNotIn(b"Traceback", result.stderr)
        return result.stdout.decode("utf-8")

    def test_unacknowledged_cut_any_name(self):
        f = self.mem / "history.md"
        f.write_bytes(b"x" * 6000)
        self.check(0)
        f.write_bytes(b"x" * 6000 + b"JIT-TRUNCATION-NOTICE")
        self.assertIn("X history", self.check(1))
        f.write_bytes(b"JIT-TRUNCATION-NOTICE" + b"x" * 6000)
        self.check(0)

    def test_nested_repetition_is_isolated(self):
        for key in ("regex", "intent_regex", "exclude_regex"):
            with self.subTest(key=key):
                self.atoms[0] = dict(name="history", path="history.md", regex=".", score=80)
                self.atoms[0][key] = r"^(\w+\s?)+$"
                self.assertIn(key, self.check(1))
                result = subprocess.run([sys.executable, "-B", str(ROOT / ".claude/hooks/inject_memory.py")],
                                        env=self.env, input=json.dumps({"prompt": "a" * 40 + "!"}).encode(),
                                        capture_output=True, timeout=5, check=True)
                self.assertIn(b"collab_rules", result.stdout)
                self.assertNotIn(b"history", result.stdout)
        self.atoms[0] = dict(name="history", path="history.md", regex=r"(\+|\*)+|\w+\s?", score=80)
        self.check(0)

    def test_quoted_delivery_limits(self):
        self.atoms[0]["score"] = "75"
        out = self.check(0, max_atom_body="6000", max_matches="3", max_total_chars="9000")
        self.assertIn("합계 상한 9000자", out)
        self.assertIn("본문 상한 6000자", out)
