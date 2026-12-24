#!/usr/bin/env python3
"""Inspect project-local Personal Harness Kit wiring without launching a client or running its commands."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# No shell evaluation. Only the forms shipped with this kit are recognized.
COMMAND = re.compile(r"(python3?) (\.claude/(?:hooks/)?[A-Za-z0-9_]+\.py)((?: [a-z]+)*)")
INJECTOR = ".claude/hooks/inject_memory.py"
CLIENTS = {
    "claude": (".claude/settings.json", "CLAUDE.md", "UserPromptSubmit"),
    "codex": (".codex/hooks.json", "AGENTS.md", "UserPromptSubmit"),
    "gemini": (".gemini/settings.json", "GEMINI.md", "BeforeAgent"),
    "grok": (".claude/settings.json", "AGENTS.md", "UserPromptSubmit"),
}


def local_file(root, path):
    """Accept regular project files only, without following links to private data."""
    try:
        absolute = path.absolute()
        parts = absolute.relative_to(root).parts
        if ".." in parts or any(root.joinpath(*parts[:i]).is_symlink() for i in range(1, len(parts) + 1)):
            return False
        absolute.resolve().relative_to(root)
        return absolute.is_file()
    except (OSError, RuntimeError, ValueError):
        return False


def scope_checks(root):
    # Only stat scoped manifest files; never open them, atom bodies or logs.
    for var, default in (("HARNESS_MEMORY_DIR", "memory"), ("HARNESS_TEAM_DIR", "team_memory")):
        override = os.environ.get(var)
        if default == "team_memory" and override and override.strip().lower() == "off":
            yield "INFO", "team memory explicitly off"
            continue
        if default == "team_memory" and not override:
            # The injector searches client project dirs before cwd for team memory.
            if any(os.environ.get(v) and Path(os.environ[v]).resolve() != root
                   for v in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR")):
                yield "SKIP", "team memory may follow another client project; not inspected"
                continue
        folder = Path(override).expanduser() if override else root / default
        manifest = folder / "_jit_manifest.json"
        try:
            manifest.resolve().relative_to(root)
        except (OSError, RuntimeError, ValueError):
            yield "SKIP", f"{var}: external scope; contents not inspected"
            continue
        if local_file(root, manifest):
            yield "OK", f"{default}: project-scoped manifest present (contents not read)"
        elif default == "team_memory" and not override:
            yield "INFO", "team memory off (no project manifest)"
        else:
            yield "FAIL", f"{default}: project manifest missing; global/client fallback not checked"
    if os.environ.get("HUB_REPO"):
        yield "INFO", "hub override set; repository not inspected or contacted"


def wiring(root, client):
    """Validate active-platform local commands and locate the prompt adapter's launcher."""
    conf, guide, event = CLIENTS[client]
    if not local_file(root, root / guide):
        raise ValueError("missing project instruction file: " + guide)
    if not local_file(root, root / conf):
        raise ValueError("missing or external project hook config: " + conf)
    try:
        data = json.loads((root / conf).read_text(encoding="utf-8"))
        hooks = data["hooks"]
        if not isinstance(hooks, dict):
            raise TypeError()
    except (UnicodeError, OSError, ValueError, KeyError, TypeError):
        raise ValueError("unreadable or invalid project hook config: " + conf) from None
    if data.get("disableAllHooks") is True:
        raise ValueError("project config disables hooks")
    found = None
    count = 0
    for name, groups in hooks.items():
        if not isinstance(groups, list):
            raise ValueError("invalid hook event groups in " + conf)
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                raise ValueError("invalid hook group in " + conf)
            for hook in group["hooks"]:
                if not isinstance(hook, dict) or hook.get("type") != "command":
                    raise ValueError("custom/non-command hook not checked (never executed)")
                cmd = hook.get("commandWindows", hook.get("command")) if os.name == "nt" else hook.get("command")
                branches = [COMMAND.fullmatch(x.strip()) for x in cmd.split("||")] if isinstance(cmd, str) else []
                if not branches or not all(branches):
                    raise ValueError("custom command not checked (never executed)")
                targets = {(m[2], m[3]) for m in branches}
                if len(targets) != 1:
                    raise ValueError("fallback invokes a different target; not checked")
                script, args = targets.pop()
                if not local_file(root, root / script):
                    raise ValueError("a configured script is missing or linked; inspect " + conf)
                launchers = [shutil.which(m[1]) for m in branches]
                launcher = next((p for p in launchers if p), None)
                if not launcher:
                    raise ValueError("configured Python launcher not found on PATH")
                count += 1
                if name == event and script == INJECTOR and not args:
                    if group.get("matcher") not in (None, "", "*"):
                        raise ValueError("conditional prompt matcher; delivery not checked")
                    found = launcher
    if found is None:
        raise ValueError("no bundled prompt injector configured for " + event)
    return count, found


def probe(root, launcher, client):
    """Run only the bundled prompt adapter, copied to disposable synthetic memory. Never run a client."""
    if not os.path.samefile(launcher, sys.executable):
        raise ValueError("configured Python differs from doctor; rerun doctor with that interpreter")
    trusted = Path(__file__).resolve().parents[1] / INJECTOR
    if (root / INJECTOR).read_bytes() != trusted.read_bytes():
        raise ValueError("project injector differs from this doctor's bundled adapter; not executed")
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        script, mem = d / INJECTOR, d / "memory"
        script.parent.mkdir(parents=True)
        mem.mkdir()
        shutil.copyfile(trusted, script)
        body = "SYNTHETIC_ADAPTER_OK"
        (mem / "probe.md").write_text(body, encoding="utf-8")
        (mem / "_jit_manifest.json").write_text(json.dumps({
            "config": {"log_enabled": False},
            "atoms": [{"name": "probe", "score": 1, "regex": "^probe$", "path": "probe.md"}]}), encoding="utf-8")
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
        env.update(HOME=tmp, USERPROFILE=tmp, HARNESS_MEMORY_DIR=str(mem), HARNESS_TEAM_DIR="off",
                   HARNESS_INJECTION_LOG="off")
        event = CLIENTS[client][2]
        event_key = "hookEventName" if client == "grok" else "hook_event_name"
        data = json.dumps({event_key: event, "prompt": "probe"}).encode("utf-8")
        result = subprocess.run([sys.executable, "-I", "-B", str(script)], input=data, cwd=tmp,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10)
        try:
            payload = json.loads(result.stdout)["hookSpecificOutput"]
            ok = payload["hookEventName"] == event and body in payload["additionalContext"]
        except (ValueError, TypeError, KeyError):
            ok = False
        if result.returncode or not ok:
            raise ValueError("direct synthetic probe did not return expected context")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=list(CLIENTS) + ["all"], default="all")
    parser.add_argument("--probe", action="store_true", help="also run the bundled injector on disposable synthetic memory")
    args = parser.parse_args()
    root = Path.cwd().resolve()
    checks = [("OK" if sys.version_info >= (3, 8) else "FAIL",
               "Python %d.%d (kit minimum 3.8)" % sys.version_info[:2])]
    checks.extend(scope_checks(root))
    for client in CLIENTS if args.client == "all" else [args.client]:
        checks.append(("INFO", client + (" CLI found on PATH; not launched" if shutil.which(client)
                                         else " CLI not found on PATH; desktop installation unknown")))
        try:
            count, launcher = wiring(root, client)
            checks.append(("OK", f"{client}: {count} project hook commands resolve; no hooks run by this check"))
            if args.probe:
                probe(root, launcher, client)
                checks.append(("OK", client + ": bundled adapter executed directly with a simulated event"))
        except ValueError as e:
            checks.append(("FAIL", client + ": " + str(e)))
        except (OSError, subprocess.TimeoutExpired, RuntimeError):
            checks.append(("FAIL", client + ": file or subprocess unavailable; probe not verified"))
    checks.append(("SKIP", "live client dispatch, trust, version compatibility and context delivery NOT tested"))
    for status, detail in checks:
        print(f"[{status}] {detail}")
    return int(any(status == "FAIL" for status, _ in checks))


if __name__ == "__main__":
    sys.exit(main())
