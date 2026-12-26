"""Behavior and tool round-trip tests, entirely in temporary synthetic folders."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "benchmarks" / "rule_retrieval_v1"))
from run import IsolatedHook, observation

RULES = [
    dict(id="sample", body="The demonstration rule must be delivered in full.", score=80, regex="ORCHID|난초"),
    dict(id="control", body="The unrelated rule is also complete.", score=90, regex="BAMBOO"),
]


class ScopedRetrieval(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.hook = IsolatedHook(Path(self.tmp.name) / "검증", RULES)
        self.hook.configure()
        self.path = self.hook.memory / "_jit_manifest.json"
        self.manifest = json.loads(self.path.read_text(encoding="utf-8"))
        self.atom = self.manifest["atoms"][0]

    def configure(self, **fields):
        self.atom.update(fields)
        self.path.write_text(json.dumps(self.manifest), encoding="utf-8")

    def observed(self, prompt):
        return observation(*self.hook.run(prompt), RULES)

    def test_legacy_and_scope(self):
        self.assertEqual(self.observed("ORCHID color?")["delivered"], ["sample"])
        self.configure(intent_regex="prune|가지치기", exclude_regex="do not|하지 마")
        self.assertEqual(self.observed("prune orchid.")["delivered"], ["sample"])
        self.assertEqual(self.observed("난초 가지치기.")["delivered"], ["sample"])
        self.assertEqual(self.observed("ORCHID color?")["delivered"], [])
        self.assertEqual(self.observed("Prune bamboo. Orchid color?")["delivered"], ["control"])
        self.assertEqual(self.observed("Do not prune orchid. BAMBOO.")["delivered"], ["control"])
        self.assertEqual(self.observed("Do not prune orchid. Prune orchid.")["delivered"], ["sample"])

    def test_scope_is_not_grammar(self):
        self.configure(intent_regex="prune", exclude_regex="do not")
        self.assertEqual(self.observed("Do not water bamboo; prune orchid.")["delivered"], ["sample", "control"])
        # Known conservative limitation: an independent negation in the same span suppresses the match.
        self.assertEqual(self.observed("Do not water bamboo and prune orchid.")["delivered"], ["control"])

    def test_bad_optional_configuration_isolated(self):
        for broken in ("[", [], "", 2, None):
            with self.subTest(broken=broken):
                self.configure(intent_regex=broken)
                self.assertEqual(self.observed("ORCHID BAMBOO prune")["delivered"], ["control"])

    def test_truncated_body_still_not_delivered(self):
        self.configure(intent_regex="prune")
        self.manifest["config"]["max_atom_body"] = 5
        self.configure()
        v = self.observed("Prune orchid")
        self.assertEqual(v["delivered"], [])
        self.assertEqual(v["log_only"], ["sample"])

    def cli(self, name, *args, ok=True):
        p = subprocess.run([sys.executable, str(REPO / "tools" / name), *args],
                           cwd=str(self.hook.root), env=self.hook.env, capture_output=True)
        text = (p.stdout + p.stderr).decode("utf-8", errors="replace")
        self.assertEqual(p.returncode == 0, ok, text)
        return text

    def test_personal_team_roundtrip_and_lint(self):
        # Existing tool assumes an always-on collab_rules atom for its crowding check.
        for name in ("sample.md", "control.md"):
            (self.hook.memory / name).unlink()
        self.path.unlink()
        (self.hook.memory / "MEMORY.md").write_text("# Test\n", encoding="utf-8")
        self.cli("new_atom.py", "feedback", "collab_rules", "Control", "--regex", ".", "--score", "100")
        self.cli("new_atom.py", "feedback", "garden", "Prune rules", "--keywords", "orchid",
                 "--intent-regex", "prune", "--exclude-regex", "do not")
        team = self.hook.root / "team_memory"
        (team / "atoms").mkdir(parents=True)
        self.hook.env["HARNESS_TEAM_DIR"] = str(team)
        self.cli("new_atom.py", "feedback", "team_garden", "Team prune", "--regex", "orchid",
                 "--intent-regex", "prune", "--exclude-regex", "do not", "--team")
        self.cli("build_manifest.py")
        for path, name in ((self.path, "garden"), (team / "_jit_manifest.json", "team_garden")):
            entry = next(a for a in json.loads(path.read_text(encoding="utf-8"))["atoms"] if a["name"] == name)
            self.assertEqual((entry["regex"], entry["intent_regex"], entry["exclude_regex"]),
                             ("orchid", "prune", "do not"))
        self.cli("build_manifest.py", "--check")
        self.cli("lint_frontmatter.py")
        self.cli("jit_check.py")
        _, logged = self.hook.run("Do not prune orchid")
        self.assertEqual(logged, ["collab_rules"])
        _, logged = self.hook.run("Prune orchid")
        self.assertEqual(set(logged), {"garden", "team:team_garden", "collab_rules"})
        self.cli("new_atom.py", "feedback", "bad_input", "Invalid", "--regex", "orchid",
                 "--intent-regex", "[", ok=False)
        self.assertFalse((self.hook.memory / "bad_input.md").exists())
        team_atom = team / "atoms" / "team_garden.md"
        team_atom.write_text(team_atom.read_text(encoding="utf-8").replace('intent_regex: "prune"', 'intent_regex: "["'),
                             encoding="utf-8")
        self.assertIn("intent_regex", self.cli("lint_frontmatter.py", ok=False))
        self.cli("build_manifest.py")
        self.assertIn("intent_regex", self.cli("jit_check.py", ok=False))
        _, logged = self.hook.run("Prune orchid")
        self.assertEqual(set(logged), {"garden", "collab_rules"})


if __name__ == "__main__":
    unittest.main()
