import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def test_retrieval_suites_have_independent_exit_codes(self):
        workflow = (ROOT / ".github/workflows/selfcheck.yml").read_text(encoding="utf-8")
        for suite in ("test_metrics.py", "test_scoped.py"):
            steps = [line.strip() for line in workflow.splitlines() if suite in line]
            self.assertEqual(len(steps), 1)
            self.assertTrue(steps[0].startswith("run: python -m unittest "), steps)
