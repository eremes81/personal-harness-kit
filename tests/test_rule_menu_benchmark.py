"""The published rule-menu numbers must match the frozen inputs and the current hook (no model calls)."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1] / "benchmarks/rule_menu_v1"


class RuleMenuBenchmarkTests(unittest.TestCase):
    def test_inputs_are_the_frozen_ones(self):
        for line in (BENCH / "FROZEN.sha256").read_text(encoding="utf-8").splitlines():
            digest, name = line.split()
            self.assertEqual(hashlib.sha256((BENCH / name).read_bytes()).hexdigest(), digest, name)

    def test_offline_regex_score_matches_the_published_results(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t, "out.json")
            subprocess.run([sys.executable, "-B", str(BENCH / "run.py"), "--json", str(out)], check=True,
                           stdout=subprocess.DEVNULL, timeout=180)
            now = json.loads(out.read_text(encoding="utf-8"))
        for path in sorted(BENCH.glob("results-*.json")):
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["cases_sha256"], now["cases_sha256"], path.name)
            self.assertEqual(saved["regex"], now["regex"], path.name)
            self.assertEqual([r["regex"] for r in saved["rows"]], [r["regex"] for r in now["rows"]], path.name)


if __name__ == "__main__":
    unittest.main()
