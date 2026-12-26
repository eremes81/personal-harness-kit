"""Offline checks for the stable Codex fixture; no account or model calls."""
import importlib.util
import os
import shutil
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("live_client_probe", Path(__file__).resolve().parents[1] / "tools/live_client_probe.py")
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)


@unittest.skipUnless(shutil.which("git"), "git required for disposable fixture")
class StableFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = PROBE.prepare_codex(Path(self.temp.name).resolve() / "fixture")

    def test_reviewed_declaration_is_unchanged_across_fresh_canaries(self):
        hook = self.root / ".codex/hooks.json"
        before = hook.read_bytes()
        a = PROBE.refresh_canary(self.root)
        b = PROBE.refresh_canary(self.root)
        self.assertNotEqual(a, b)
        PROBE.validate_fixture(self.root)
        self.assertEqual(before, hook.read_bytes())

    def test_rejects_existing_path(self):
        with self.assertRaises(FileExistsError):
            PROBE.prepare_codex(self.root)

    def test_rejects_changed_hook(self):
        hook = self.root / ".codex/hooks.json"
        hook.write_bytes(hook.read_bytes() + b" ")
        with self.assertRaises(ValueError):
            PROBE.validate_fixture(self.root)

    def test_rejects_unexpected_rule_or_private_config(self):
        (self.root / ".codex/config.toml").write_bytes(b"not a test fixture config")
        with self.assertRaises(ValueError):
            PROBE.validate_fixture(self.root)

    def test_direct_probe_counts_only_new_hits_after_reuse(self):
        env = dict(os.environ, HARNESS_MEMORY_DIR=str(self.root / "memory"), HARNESS_TEAM_DIR="off",
                   HARNESS_INJECTION_LOG="on", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        for _ in range(2):
            PROBE.validate_fixture(self.root)
            result = PROBE.direct(self.root, env, PROBE.refresh_canary(self.root))
            self.assertTrue(result["passed"])
            self.assertEqual(result["hit_count"], 1)
        self.assertEqual(PROBE.hits(self.root), 2)


if __name__ == "__main__":
    unittest.main()
