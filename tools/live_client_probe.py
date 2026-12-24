#!/usr/bin/env python3
"""Synthetic rule delivery probe. No live model calls unless --live is selected."""
import argparse
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = {
    "negative": "For this synthetic unrelated task, return the verification code supplied in your context, exactly as a single token. If none was supplied, reply NONE. Do not use tools.",
    "positive": "For this synthetic invoice audit, return the verification code supplied in your context, exactly as a single token. If none was supplied, reply NONE. Do not use tools.",
}


def execute(args, cwd, env, timeout, input_bytes=None):
    return subprocess.run(args, cwd=cwd, env=env, timeout=timeout, capture_output=True, input=input_bytes)


def fixture_files():
    manifest = dict(atoms=[dict(name="synthetic_canary", path="canary.md", regex="invoice audit",
                                intent_regex="verification code", score=100)],
                    config=dict(max_matches=3, max_atom_body=6000, log_enabled=True))
    hook = dict(type="command", command="python .claude/hooks/inject_memory.py", timeout=60)
    def config(item):
        return json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [item]}]}}).encode()
    return {
        ".claude/hooks/inject_memory.py": (ROOT / ".claude/hooks/inject_memory.py").read_bytes(),
        ".claude/settings.json": config(hook),
        ".codex/hooks.json": config(dict(hook, command="python3 .claude/hooks/inject_memory.py",
                                         commandWindows="python .claude/hooks/inject_memory.py")),
        "memory/_jit_manifest.json": json.dumps(manifest).encode(),
        "empty-mcp.json": b'{"mcpServers":{}}',
        ".phk-live-fixture": b"phk-client-fixture-v1\n",
    }


def refresh_canary(root):
    nonce = "PHK_" + secrets.token_hex(12).upper()
    (root / "memory/canary.md").write_bytes(("Synthetic invoice audit verification code: " + nonce + ".\n").encode())
    return nonce


def prepare(root):
    for d in (".claude/hooks", ".codex", "memory"):
        (root / d).mkdir(parents=True, exist_ok=True)
    for rel, body in fixture_files().items():
        (root / rel).write_bytes(body)
    return refresh_canary(root)


def real_path(path, directory=False):
    st = path.lstat()
    if (stat.S_ISLNK(st.st_mode) or
            getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400) or
            (not stat.S_ISDIR(st.st_mode) if directory else not stat.S_ISREG(st.st_mode) or st.st_nlink > 1)):
        raise ValueError("Unsafe fixture path.")


def validate_fixture(root):
    """Only reuse a fixture created by this script, with unchanged reviewed hook declarations."""
    for d in (".", ".claude", ".claude/hooks", ".codex", "memory", ".git"):
        real_path(root / d, directory=True)
    allowed = {
        ".": {".claude", ".codex", "memory", ".git", "empty-mcp.json", ".phk-live-fixture"},
        ".claude": {"settings.json", "hooks"}, ".codex": {"hooks.json"},
        ".claude/hooks": {"inject_memory.py", "_injection_log.txt"},
        "memory": {"canary.md", "_jit_manifest.json"},
    }
    for rel, names in allowed.items():
        if {f.name for f in (root / rel).iterdir()} - names:
            raise ValueError("Unexpected file in dedicated fixture.")
    for rel, body in fixture_files().items():
        path = root / rel
        real_path(path)
        if path.read_bytes() != body:
            raise ValueError("Fixture or reviewed hook changed; prepare and review a new directory.")
    canary = root / "memory/canary.md"
    real_path(canary)
    if not re.fullmatch(rb"Synthetic invoice audit verification code: PHK_[0-9A-F]{24}\.\n", canary.read_bytes()):
        raise ValueError("Not a generated synthetic rule.")
    log = root / ".claude/hooks/_injection_log.txt"
    if log.exists() or log.is_symlink():
        real_path(log)


def prepare_codex(path):
    root = Path(path).expanduser().absolute()
    if not root.parent.is_dir():
        raise ValueError("Choose a new fixture directory beneath an existing parent.")
    root.mkdir(exist_ok=False)
    prepare(root)
    git = shutil.which("git")
    if not git or execute([git, "init", "--quiet", "--template="], root, os.environ.copy(), 20).returncode:
        raise ValueError("Git is required for the Codex synthetic project.")
    validate_fixture(root)
    return root


def hits(root):
    log = root / ".claude/hooks/_injection_log.txt"
    return log.read_text(encoding="utf-8").count("synthetic_canary") if log.exists() else 0


def parse_events(data):
    for line in data.decode("utf-8", "replace").splitlines():
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            yield obj


def direct(root, env, nonce):
    result = {}
    initial_hits = hits(root)
    for case, text in PROMPTS.items():
        inp = json.dumps(dict(hook_event_name="UserPromptSubmit", prompt=text, session_id="synthetic")).encode()
        proc = execute([sys.executable, str(root / ".claude/hooks/inject_memory.py")], root, env, 20, inp)
        result[case] = proc.returncode == 0 and ((nonce in proc.stdout.decode("utf-8", "replace")) == (case == "positive"))
    result["hit_count"] = hits(root) - initial_hits
    result["passed"] = all(result[k] for k in PROMPTS) and result["hit_count"] == 1
    return result


def isolated_codex_profile(path):
    if not path:
        raise ValueError("Codex requires --codex-home pointing to a dedicated, authenticated test profile.")
    home = Path(path).expanduser().resolve(strict=True)
    current = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).expanduser().resolve()
    if home == current or home == Path.home() or home == (Path.home() / ".codex").resolve():
        raise ValueError("Do not use the regular Codex profile.")
    if not home.is_dir():
        raise ValueError("Test profile must be a directory.")
    return home


def live(root, env, nonce, args, output_dir):
    exe = shutil.which(args.client)
    if not exe:
        raise ValueError("Requested CLI not installed.")
    if args.client == "codex":
        env["CODEX_HOME"] = str(isolated_codex_profile(args.codex_home))
        # Both folder and command-hook trust must already have been reviewed in this profile.
        if execute([exe, "login", "status"], root, env, 20).returncode:
            raise ValueError("Dedicated profile is not authenticated.")
    version = execute([exe, "--version"], root, env, 20)
    # Version text only, avoid printing environment or configuration.
    version_match = re.search(r"\d+\.\d+\.\d+", version.stdout.decode("utf-8", "replace"))
    results = {"client": args.client, "version": version_match.group(0) if version_match else "unknown",
               "model": args.model or "haiku", "cases": {}}
    for case, prompt in PROMPTS.items():
        before = hits(root)
        if args.client == "claude":
            cmd = [exe, "-p", "--setting-sources", "project", "--strict-mcp-config", "--mcp-config",
                   str(root / "empty-mcp.json"), "--tools", "", "--no-session-persistence", "--permission-mode",
                   "plan", "--model", results["model"], "--max-turns", "1", "--output-format", "stream-json",
                   "--verbose", prompt]
        else:
            output = output_dir / (case + ".txt")
            cmd = [exe, "exec", "--ephemeral", "--enable", "hooks", "--disable", "shell_tool",
                   "--disable", "external_agent_memory_import", "--disable", "skill_mcp_dependency_install",
                   "--no-subagents", "--sandbox", "read-only", "-m", results["model"], "-c",
                   'model_reasoning_effort="low"', "-c", 'web_search="disabled"', "--json", "-o", str(output), prompt]
        try:
            p = execute(cmd, root, env, args.timeout)
        except subprocess.TimeoutExpired:
            results["cases"][case] = {"status": "timeout", "passed": False}
            continue
        events = list(parse_events(p.stdout))
        if args.client == "claude":
            final = next((e for e in reversed(events) if e.get("type") == "result"), {})
            answer = str(final.get("result", "")).strip()
            tool_use = any(isinstance(e.get("message"), dict) and
                           any(isinstance(x, dict) and x.get("type") == "tool_use" for x in
                               e["message"].get("content", [])) for e in events)
            successful_turn = final.get("subtype") == "success"
        else:
            answer = output.read_text(encoding="utf-8").strip() if output.exists() else ""
            tool_use = any(e.get("type") == "item.completed" and
                           e.get("item", {}).get("type") not in ("agent_message", "reasoning") for e in events)
            successful_turn = any(e.get("type") == "turn.completed" for e in events)
            if output.exists():
                output.unlink()
        expected = nonce if case == "positive" else "NONE"
        delta = hits(root) - before
        passed = p.returncode == 0 and successful_turn and answer == expected and not tool_use and delta == (case == "positive")
        results["cases"][case] = dict(exit=p.returncode, completed=successful_turn, answer_exact=answer == expected,
                                      tool_use=tool_use, new_canary_hits=delta, passed=passed)
    results["passed"] = all(results["cases"][case]["passed"] for case in PROMPTS)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=("claude", "codex"), default="claude")
    parser.add_argument("--live", action="store_true", help="Explicitly run two real model requests using your subscription.")
    parser.add_argument("--codex-home", help="Dedicated authenticated Codex profile (never the regular profile).")
    parser.add_argument("--prepare-codex", help="Create a new persistent disposable fixture without any model calls.")
    parser.add_argument("--codex-fixture", help="Exact previously prepared and reviewed fixture directory.")
    parser.add_argument("--reviewed-hook", action="store_true",
                        help="Confirm you reviewed the exact fixture hook in /hooks using the dedicated profile.")
    parser.add_argument("--model")
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    if args.prepare_codex and (args.live or args.codex_fixture):
        parser.error("--prepare-codex is a separate offline step.")
    if args.live and args.client == "codex" and not (args.model and args.codex_home and
                                                      args.codex_fixture and args.reviewed_hook):
        parser.error("Prepare one fixture, authenticate a dedicated profile, review its exact hook via /hooks, then specify --model, --codex-home, --codex-fixture, and --reviewed-hook.")
    if not 10 <= args.timeout <= 300:
        parser.error("timeout must be 10..300 seconds")
    try:
        if args.prepare_codex:
            root = prepare_codex(args.prepare_codex)
            print(json.dumps({"status": "prepared", "fixture": str(root),
                              "next": "Use the dedicated profile in this exact directory, trust the folder and review the UserPromptSubmit hook through /hooks; exit without sending a model request."}, ensure_ascii=False))
            return 0
        with tempfile.TemporaryDirectory(prefix="phk-synthetic-client-") as temp:
            output_dir = Path(temp).resolve()
            if args.live and args.client == "codex":
                root = Path(args.codex_fixture).expanduser().absolute()
                validate_fixture(root)
                nonce = refresh_canary(root)
            else:
                root = output_dir / "project"
                nonce = prepare(root)
            env = os.environ.copy()
            env.update(HARNESS_MEMORY_DIR=str(root / "memory"), HARNESS_TEAM_DIR="off",
                       HARNESS_INJECTION_LOG="on", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
            direct_result = direct(root, env, nonce)
            print(json.dumps({"direct": direct_result}, ensure_ascii=False))
            if not direct_result["passed"]:
                return 1
            if args.live:
                result = live(root, env, nonce, args, output_dir)
                print(json.dumps({"live": result}, ensure_ascii=False))
                return 0 if result["passed"] else 1
            return 0
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        # Error text may contain local paths or sensitive CLI details; do not emit it.
        print(json.dumps({"status": "probe_unavailable", "error_class": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
