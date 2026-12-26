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
            return [(" M", "a.txt")] if dirty and paths in ([], ["."], ["a.txt"], ["b.txt"], ["sub/b.txt"]) else []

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

    bash_substitutions = [
        "git checkout $(git rev-parse HEAD) -- a.txt",
        "git checkout `git rev-parse HEAD` -- a.txt",
        "git restore --source=$(git rev-parse HEAD) a.txt",
        "git restore -s $(git rev-parse HEAD) -- a.txt",
        "git checkout $(git merge-base HEAD HEAD) -- sub/b.txt && echo ok",
        "git reset $(git rev-parse HEAD) --hard",
        "git -C $(pwd) reset --hard",
    ]
    ps_substitutions = [
        "git checkout (git rev-parse HEAD) -- a.txt",
        "git checkout $(git rev-parse HEAD) -- a.txt",
        "git restore --source (git rev-parse HEAD) a.txt",
    ]
    safe_bash_substitutions = [
        "git log $(git merge-base HEAD HEAD)..HEAD -- a.txt",
        "git diff $(git rev-parse HEAD) -- a.txt > out.txt",
        "echo $(git status --short) -- a.txt",
        "git checkout $(git branch --show-current)",
        "arr=(a b c); echo ${arr[0]}; git status",
        "f() { git status; }; f",
    ]
    safe_ps_substitutions = [
        "$h = @{ a = 1 }; git status",
        "Get-ChildItem | ForEach-Object { git log -- $_.Name }",
    ]

    def test_substitutions_preserve_outer_targets(self):
        for tool, commands in (("Bash", self.bash_substitutions), ("PowerShell", self.ps_substitutions)):
            for cmd in commands:
                with self.subTest(cmd=cmd):
                    self.assertEqual(self.decide(cmd, tool), "ask")
                    if " -C " not in cmd:
                        self.assertIsNone(self.decide(cmd, tool, dirty=False))

    def test_safe_substitutions_and_groups(self):
        for tool, commands in (("Bash", self.safe_bash_substitutions),
                               ("PowerShell", self.safe_ps_substitutions)):
            for cmd in commands:
                with self.subTest(cmd=cmd):
                    self.assertIsNone(self.decide(cmd, tool))

    def test_substitution_scope_and_arguments(self):
        cwd = os.getcwd()
        cmd = "git restore --source=$(cd sub && git rev-parse HEAD) -- a.txt && git status"
        inner, outer, after = guard.sh.calls(cmd, cwd)
        self.assertEqual(inner, (os.path.join(cwd, "sub"), "git", "rev-parse", ["HEAD"]))
        self.assertEqual(outer[:3], (cwd, "git", "restore"))
        self.assertEqual(len(outer[3]), 3)
        self.assertTrue(outer[3][0].startswith("--source="))
        self.assertTrue(guard.sh.has_dynamic(outer[3][:1]))
        self.assertEqual(outer[3][1:], ["--", "a.txt"])
        self.assertEqual(after, (cwd, "git", "status", []))
        self.assertEqual(self.decide("echo $(git reset --hard) done", "Bash"), "ask")
        self.assertEqual(self.decide("Write-Output (git reset --hard) done", "PowerShell"), "ask")
        self.assertEqual(self.decide("git checkout -- (git diff --name-only)", "PowerShell"), "ask")
        self.assertEqual(self.decide("git -C $(git rev-parse --show-toplevel) checkout -- .", "Bash"), "ask")
        self.assertIsNone(self.decide("git -C $(pwd) status", "Bash"))
        self.assertIsNone(self.decide("git -C $(pwd) clean -nfd", "Bash"))
        self.assertIsNone(self.decide("git reset $(git rev-parse HEAD) --soft", "Bash"))
        self.assertEqual(self.decide("git -C $(pwd) clean -fd", "Bash"), "ask")
        self.assertEqual(self.decide("git -C $(pwd) stash clear", "Bash"), "ask")

    def test_condition_commands_and_launcher_flags(self):
        for cmd in ("if git reset --hard; then echo ok; fi",
                    "while git checkout -- .; do break; done",
                    "env -i git reset --hard", "command -p git reset --hard",
                    "time -p git reset --hard"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd, "Bash"), "ask")
                self.assertIsNone(self.decide(cmd, "Bash", dirty=False))
        for cmd in ("if echo git reset --hard; then git status; fi",
                    "while git diff; do echo git checkout -- .; done",
                    "env -i echo git reset --hard", "command -v git reset --hard",
                    "time -p printf 'git checkout -- .'"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.decide(cmd, "Bash"))

    def test_xargs_appended_paths_are_dynamic(self):
        cmd = "git diff --name-only | xargs git checkout --"
        self.assertEqual(self.decide(cmd, "Bash"), "ask")
        self.assertEqual(self.decide(cmd, "Bash", dirty=False), "ask")
        self.assertIsNone(self.decide("xargs echo git checkout --", "Bash"))
        self.assertIsNone(self.decide("xargs git restore --staged --", "Bash"))
        self.assertIsNone(self.decide("xargs git clean -nfd --", "Bash"))
