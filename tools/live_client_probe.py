#!/usr/bin/env python3
"""Synthetic rule delivery probe. No live model calls unless --live is selected."""
import argparse
import json
import os
import re
import secrets
import shutil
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


def prepare(root):
    for d in (".claude/hooks", ".codex", "memory"):
        (root / d).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / ".claude/hooks/inject_memory.py", root / ".claude/hooks/inject_memory.py")
    nonce = "PHK_" + secrets.token_hex(12).upper()
    (root / "memory/canary.md").write_bytes(("Synthetic invoice audit verification code: " + nonce + ".\n").encode())
    manifest = dict(atoms=[dict(name="synthetic_canary", path="canary.md", regex="invoice audit",
                                intent_regex="verification code", score=100)],
                    config=dict(max_matches=3, max_atom_body=6000, log_enabled=True))
    (root / "memory/_jit_manifest.json").write_bytes(json.dumps(manifest).encode())
    hook = dict(type="command", command="python .claude/hooks/inject_memory.py", timeout=60)
    config = lambda item: {"hooks": {"UserPromptSubmit": [{"hooks": [item]}]}}
    (root / ".claude/settings.json").write_bytes(json.dumps(config(hook)).encode())
    (root / ".codex/hooks.json").write_bytes(json.dumps(config(dict(hook, command="python3 .claude/hooks/inject_memory.py",
                                                                   commandWindows="python .claude/hooks/inject_memory.py"))).encode())
    (root / "empty-mcp.json").write_bytes(b'{"mcpServers":{}}')
    return nonce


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
    for case, text in PROMPTS.items():
        inp = json.dumps(dict(hook_event_name="UserPromptSubmit", prompt=text, session_id="synthetic")).encode()
        proc = execute([sys.executable, str(root / ".claude/hooks/inject_memory.py")], root, env, 20, inp)
        result[case] = proc.returncode == 0 and ((nonce in proc.stdout.decode("utf-8", "replace")) == (case == "positive"))
    result["hit_count"] = hits(root)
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


def live(root, env, nonce, args):
    exe = shutil.which(args.client)
    if not exe:
        raise ValueError("Requested CLI not installed.")
    if args.client == "codex":
        env["CODEX_HOME"] = str(isolated_codex_profile(args.codex_home))
        # Authentication and normal trust are restricted to this dedicated profile.
        git = shutil.which("git")
        if not git or execute([git, "init", "--quiet"], root, env, 20).returncode:
            raise ValueError("Git is required for the Codex synthetic project.")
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
            output = root.parent / (root.name + "-" + case + ".txt")
            cmd = [exe, "exec", "--ephemeral", "--trust", "--enable", "hooks", "--disable", "shell_tool",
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
    parser.add_argument("--model")
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    if args.live and args.client == "codex" and not args.model:
        parser.error("Specify an available Codex model using --model.")
    if not 10 <= args.timeout <= 300:
        parser.error("timeout must be 10..300 seconds")
    try:
        with tempfile.TemporaryDirectory(prefix="phk-synthetic-client-") as temp:
            root = Path(temp).resolve() / "project"
            nonce = prepare(root)
            env = os.environ.copy()
            env.update(HARNESS_MEMORY_DIR=str(root / "memory"), HARNESS_TEAM_DIR="off",
                       HARNESS_INJECTION_LOG="on", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
            direct_result = direct(root, env, nonce)
            print(json.dumps({"direct": direct_result}, ensure_ascii=False))
            if not direct_result["passed"]:
                return 1
            log = root / ".claude/hooks/_injection_log.txt"
            if log.exists():
                log.unlink()
            if args.live:
                result = live(root, env, nonce, args)
                print(json.dumps({"live": result}, ensure_ascii=False))
                return 0 if result["passed"] else 1
            return 0
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        # Error text may contain local paths or sensitive CLI details; do not emit it.
        print(json.dumps({"status": "probe_unavailable", "error_class": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
