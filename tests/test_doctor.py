"""Exercise the documented command against synthetic projects; never use real memory."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
DOCTOR = KIT / "tools/doctor.py"


class DoctorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "한글 project"
        self.root.mkdir()
        for guide in ("CLAUDE.md", "AGENTS.md", "GEMINI.md"):
            (self.root / guide).touch()
        self.conf = self.root / ".claude/settings.json"
        for local in (".claude/settings.json", ".codex/hooks.json", ".gemini/settings.json"):
            dest = self.root / local
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(KIT / local, dest)
        hooks = self.root / ".claude/hooks"
        hooks.mkdir()
        for source in (KIT / ".claude/hooks").glob("*.py"):
            shutil.copyfile(source, hooks / source.name)
        mem = self.root / "memory"
        mem.mkdir()
        (mem / "_jit_manifest.json").write_bytes(b"\xffPRIVATE_MEMORY_SENTINEL")
        (hooks / "_injection_log.txt").write_bytes(b"PRIVATE_LOG_SENTINEL")
        self.env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "PATHEXT", "TEMP",
                                               "TMP", "TMPDIR") if k in os.environ}
        # Bind the fixture launchers to this interpreter, including versioned Unix installs.
        bindir = Path(sys.executable).parent
        if os.name != "nt":
            bindir = self.base / "bin"
            bindir.mkdir()
            for name in ("python", "python3"):
                (bindir / name).symlink_to(sys.executable)
        self.env["PATH"] = str(bindir) + os.pathsep + self.env.get("PATH", "")
        self.env.update(HOME=str(self.base), USERPROFILE=str(self.base), PYTHONUTF8="1")

    def invoke(self, *args, cwd=None):
        p = subprocess.run([sys.executable, "-B", str(DOCTOR), *args], env=self.env, cwd=cwd or self.root,
                           capture_output=True, timeout=20)
        out = p.stdout.decode() + p.stderr.decode()
        for hidden in ("PRIVATE_MEMORY_SENTINEL", "PRIVATE_LOG_SENTINEL", "DO_NOT_ECHO",
                       str(self.base), "Traceback"):
            self.assertNotIn(hidden, out)
        return p.returncode, out

    def change(self, fn):
        data = json.loads(self.conf.read_text(encoding="utf-8"))
        fn(data)
        self.conf.write_text(json.dumps(data), encoding="utf-8")

    def test_all_project_configs_direct_synthetic_probe_no_project_changes(self):
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        rc, out = self.invoke("--probe")
        self.assertEqual(rc, 0, out)
        self.assertEqual(out.count("executed directly with a simulated event"), 4)
        self.assertIn("context delivery NOT tested", out)
        self.assertEqual(before, snapshot())

    def test_default_never_runs_a_hook(self):
        (self.root / ".claude/hooks/inject_memory.py").write_text("raise RuntimeError()", encoding="utf-8")
        rc, out = self.invoke("--client", "claude")
        self.assertEqual(rc, 0)
        self.assertNotIn("executed directly", out)
        rc, out = self.invoke("--client", "claude", "--probe")
        self.assertEqual(rc, 1)
        self.assertIn("not executed", out)

    def test_missing_session_script(self):
        (self.root / ".claude/hooks/role_line.py").unlink()
        rc, out = self.invoke("--client", "claude")
        self.assertEqual(rc, 1)
        self.assertIn("configured script is missing", out)

    def test_wrong_prompt_target(self):
        self.change(lambda d: d["hooks"]["UserPromptSubmit"][0]["hooks"][0].update(
            command="python .claude/hooks/role_line.py"))
        rc, out = self.invoke("--client", "claude", "--probe")
        self.assertEqual(rc, 1)
        self.assertIn("no bundled prompt injector", out)

    def test_unrecognized_shell_never_executed_or_printed(self):
        self.change(lambda d: d["hooks"]["UserPromptSubmit"][0]["hooks"][0].update(
            command="echo DO_NOT_ECHO > executed.txt"))
        rc, out = self.invoke("--client", "claude", "--probe")
        self.assertEqual(rc, 1)
        self.assertIn("never executed", out)
        self.assertFalse((self.root / "executed.txt").exists())

    def test_wrong_project_root_fails(self):
        rc, out = self.invoke("--client", "gemini", cwd=self.base)
        self.assertEqual(rc, 1)
        self.assertIn("missing project instruction", out)

    def test_private_overrides_are_not_echoed_and_probe_uses_synthetic_memory(self):
        self.env.update(HARNESS_MEMORY_DIR=str(self.base / "DO_NOT_ECHO"), HARNESS_TEAM_DIR="off")
        rc, out = self.invoke("--client", "codex", "--probe")
        self.assertEqual(rc, 0, out)
        self.assertIn("external scope; contents not inspected", out)

    def test_probe_with_another_launcher_on_parent_path(self):
        self.assertTrue(os.path.samefile(shutil.which("python", path=self.env["PATH"]), sys.executable))
        rc, out = self.invoke("--client", "claude", "--probe")
        self.assertEqual(rc, 0, out)

    def test_probe_rejects_an_explicit_mismatch(self):
        launcher = self.base / ("python.exe" if os.name == "nt" else "python")
        launcher.touch()
        launcher.chmod(0o755)
        self.env["PATH"] = str(self.base)
        rc, out = self.invoke("--client", "claude", "--probe")
        self.assertEqual(rc, 1, out)
        self.assertIn("configured Python differs", out)

    def test_python_not_on_path(self):
        self.env["PATH"] = ""
        rc, out = self.invoke("--client", "grok")
        self.assertEqual(rc, 1)
        self.assertIn("Python launcher not found", out)

    def test_disabled_hooks(self):
        self.change(lambda d: d.update(disableAllHooks=True))
        rc, out = self.invoke("--client", "claude", "--probe")
        self.assertEqual(rc, 1)
        self.assertIn("disables hooks", out)

    def test_malformed_config_does_not_expose_contents(self):
        self.conf.write_text("DO_NOT_ECHO", encoding="utf-8")
        rc, out = self.invoke("--client", "claude")
        self.assertEqual(rc, 1)
        self.assertIn("invalid project hook config", out)


if __name__ == "__main__":
    unittest.main()
