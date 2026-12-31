import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPLAY = ROOT / "examples/rule-lifecycle/replay.py"


class RuleLifecycleReplayTests(unittest.TestCase):
    def test_replay_leaves_an_existing_team_memory_untouched(self):
        # build_manifest.py rewrites the team manifest wherever these variables point.
        for var in ("HARNESS_TEAM_DIR", "CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR"):
            with self.subTest(var=var), tempfile.TemporaryDirectory(prefix="팀 폴더 ") as tmp:
                team = Path(tmp) / "team_memory"
                (team / "atoms").mkdir(parents=True)
                (team / "_jit_manifest.json").write_text('{"atoms": [], "marker": "keep"}', encoding="utf-8")
                (team / "atoms" / "sample.md").write_text(
                    '---\nname: sample\ndescription: "Fixture"\nstatus: active\n'
                    'jit:\n  regex: "effect_id"\n  score: 99\n---\n\nTeam body.\n', encoding="utf-8")

                def snapshot():
                    return {p.relative_to(tmp).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
                            for p in Path(tmp).rglob("*") if p.is_file()}

                before = snapshot()
                env = {k: v for k, v in os.environ.items()
                       if not k.startswith(("HARNESS_", "CLAUDE_", "GEMINI_"))}
                env[var] = str(team if var == "HARNESS_TEAM_DIR" else tmp)
                result = subprocess.run([sys.executable, "-B", str(REPLAY)], env=env, cwd=str(ROOT),
                                        capture_output=True, timeout=120)
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
                self.assertIn(b"PASS", result.stdout)
                self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
