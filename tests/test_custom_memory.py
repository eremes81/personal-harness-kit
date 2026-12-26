"""The bundled checks must still exercise hooks after replacing the example atoms."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CustomMemoryTests(unittest.TestCase):
    def test_personal_and_enabled_team(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for folder in ("tools", ".claude/hooks", "examples/team_memory"):
                shutil.copytree(ROOT / folder, base / folder, ignore=shutil.ignore_patterns("__pycache__", "*.txt"))
            shutil.copytree(base / "examples/team_memory", base / "team_memory")
            mem = base / "memory"
            mem.mkdir()
            (mem / "_jit_manifest.json").write_bytes(b"{}")
            (mem / "custom.md").write_text(
                "---\nname: custom\ndescription: example\nmetadata:\n  type: feedback\n"
                "jit:\n  regex: custom\n  score: 70\n---\nbody\n", encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if not k.startswith(("HARNESS_", "CLAUDE_", "GEMINI_"))}
            env.update(HOME=tmp, USERPROFILE=tmp, PYTHONIOENCODING="utf-8")
            subprocess.run([sys.executable, "-B", "tools/build_manifest.py"], env=env, cwd=base,
                           capture_output=True, check=True, timeout=30)
            code = """
import sys
from pathlib import Path
sys.path.insert(0, 'tools')
import kit_selfcheck as k
home = Path('home').resolve()
home.mkdir()
k.check_inject(home)
k.check_jit_check_selftest()
k.check_team()
for state, item, note in k.results:
    if state != 'OK':
        print(item, note)
sys.exit(int(any(row[0] != 'OK' for row in k.results)))
"""
            result = subprocess.run([sys.executable, "-B", "-c", code], env=env, cwd=base,
                                    capture_output=True, timeout=180)
            self.assertEqual(result.returncode, 0, (result.stdout + result.stderr).decode("utf-8"))
            self.assertEqual([a["name"] for a in json.loads(
                (mem / "_jit_manifest.json").read_text(encoding="utf-8"))["atoms"]], ["custom"])
