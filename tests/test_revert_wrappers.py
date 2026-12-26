"""Exercise guard decisions with synthetic status, without executing the input commands."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/hooks"))
import revert_guard as guard


class WrapperTests(unittest.TestCase):
    bash = [
        "git clean -fd > out.txt", "git clean -fd 2> err.txt 1>&2", "git checkout -- b.txt>out",
        "{ git reset --hard; }", "! git reset --hard", "if true; then git reset --hard; fi",
        "for f in a; do git checkout -- a.txt; done", "timeout -k 5 30s git reset --hard",
        "timeout --signal=KILL 30 git clean -fd", "nice -n 5 git reset --hard",
        "stdbuf -oL git reset --hard", "setsid git reset --hard", "exec git reset --hard",
        "sudo -u me git reset --hard", 'eval "git reset --hard"', "x=$(git reset --hard)",
        "`git reset --hard`",
    ]
    ps = [
        "git clean -fd *> out.txt", "(git reset --hard)", "& { git reset --hard }",
        "if ($true) { git checkout -- . }", 'pwsh -Command "git reset --hard"',
        'powershell -NoProfile -Command "git checkout -- ."', "cmd /c git reset --hard",
    ]
    safe_bash = [
        'git commit -m "fix (git checkout -- .)" 2>&1', """bash -c 'echo "git reset --hard"'""",
        "timeout 5 echo git reset --hard", "bash script.sh git reset --hard", "git diff > out.patch",
        "git log --grep='reset --hard' > a.txt", r"printf '%s\n' 'timeout 30 git reset --hard'",
    ]
    safe_ps = ['pwsh -Command "git status"', 'Write-Output "git reset --hard"']

    def decide(self, cmd, tool, dirty=True):
        sh = guard.sh
        payload = {"tool_name": tool, "tool_input": {"command": cmd}}
        def status(cwd, paths):
            return [(" M", "a.txt")] if dirty and paths in ([], ["."], ["a.txt"], ["b.txt"]) else []

        def dry_run(args, cwd):
            self.assertIn("-n", args)
            return 0, "Would remove new.txt" if dirty and args[-1] == "--" else ""

        with patch.object(sh, "read_payload", return_value=payload), patch.object(sh, "setup_stdout"), \
                patch.object(sh, "porcelain", status), patch.object(sh, "run", dry_run), \
                patch.object(sh, "git_root", return_value=os.getcwd()), patch.object(sh, "decide") as decision, \
                patch.dict(os.environ, HARNESS_UNATTENDED="0", HARNESS_GUARD_ASK_OFF=""):
            self.assertEqual(guard.main(), 0)
            return decision.call_args[0][0] if decision.called else None

    def test_dirty_and_clean_targets(self):
        for tool, commands in (("Bash", self.bash), ("PowerShell", self.ps)):
            for cmd in commands:
                with self.subTest(cmd=cmd):
                    self.assertEqual(self.decide(cmd, tool), "ask")
                    self.assertIsNone(self.decide(cmd, tool, dirty=False))

    def test_arguments_and_harmless_commands(self):
        for tool, commands in (("Bash", self.safe_bash), ("PowerShell", self.safe_ps)):
            for cmd in commands:
                with self.subTest(cmd=cmd):
                    self.assertIsNone(self.decide(cmd, tool))
