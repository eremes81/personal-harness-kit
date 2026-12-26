"""Install copies under a disposable home with conflicting manifests."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MemoryLocationTests(unittest.TestCase):
    def test_global_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            install = home / ".claude"
            project = home / "한글 project"
            project.mkdir()
            env = {k: v for k, v in os.environ.items() if not k.startswith(("HARNESS_", "CLAUDE_", "GEMINI_"))}
            env.update(HOME=str(home), USERPROFILE=str(home), CLAUDE_PROJECT_DIR=str(project),
                       PYTHONIOENCODING="utf-8", CLAUDE_MEMORY_PROJECT_KEY="key")
            for directory, sources in (("hooks", ["inject_memory", "hub_git_sync", "open_items_line", "retro_check"]),
                                       ("tools", ["frontmatter", "jit_check"])):
                dest = install / directory
                dest.mkdir(parents=True)
                for name in sources:
                    source = ROOT / (".claude" if directory == "hooks" else "") / directory
                    shutil.copyfile(source / (name + ".py"), dest / (name + ".py"))
            code = """
import importlib, json, sys
sys.path[:0] = ['.claude/tools', '.claude/hooks']
paths, streams = [], []
for name in ['frontmatter', 'jit_check', 'open_items_line', 'hub_git_sync', 'retro_check', 'inject_memory']:
    streams.extend([sys.stdout, sys.stderr])
    module = importlib.import_module(name)
    find = getattr(module, 'memory_dir', None) or module._memory_dir
    paths.append(str(find()))
print(json.dumps(paths))
"""
            for base in (home, project, install):
                (base / "memory").mkdir()
                (base / "memory/_jit_manifest.json").write_bytes(b"{}")
            for expected in (install / "memory", project / "memory", home / "override"):
                if expected.parent == project:
                    (install / "memory/_jit_manifest.json").unlink()
                elif expected.parent == home:
                    env["HARNESS_MEMORY_DIR"] = str(expected)
                p = subprocess.run([sys.executable, "-B", "-c", code], cwd=home,
                                   capture_output=True, env=env, timeout=20)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(json.loads(p.stdout), [str(expected)] * 6)
