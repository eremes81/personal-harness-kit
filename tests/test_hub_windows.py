"""Exercise timeout and abrupt shutdown in an isolated Windows hub."""
import os
import runpy
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

HOOK = Path(__file__).resolve().parents[1] / ".claude/hooks/hub_git_sync.py"


@unittest.skipUnless(os.name == "nt", "Windows process and file semantics")
class WindowsHubTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "한글 hub"
        (self.repo / ".git").mkdir(parents=True)
        self.env = dict(os.environ, HUB_REPO=str(self.repo), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, HOME=tmp.name, USERPROFILE=tmp.name)
        with patch.dict(os.environ, self.env):
            self.hub = runpy.run_path(str(HOOK))

    def test_child_does_not_hold_output_pipes_after_timeout(self):
        start = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            self.hub["git"]("-c", "alias.delay=!sleep 10", "delay", timeout=2)
        self.assertLess(time.monotonic() - start, 8)

    def test_abrupt_exit_releases_lock(self):
        code = ("import os, runpy, sys\nhub = runpy.run_path(sys.argv[1])\n"
                "assert hub['acquire']()\nassert not hub['acquire']()\nos._exit(0)")
        subprocess.run([sys.executable, "-B", "-c", code, str(HOOK)], env=self.env,
                       check=True, timeout=20)
        self.assertFalse(Path(self.hub["LOCK"]).exists())
