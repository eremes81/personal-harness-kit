"""Replay rule promotion and retirement using the kit's actual index and hook.

Part 1 (effect_id) follows README.md. Part 2 (verify after enable) follows case-enable.md:
it shows only how injection changes when a pending rule is promoted. In the real memory
that rule is still pending, and model output is not replayed here."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEGACY = "legacy_effect_id"
REVISED = "effect_id_export_qa"
PROMPTS = {
    "export": "[EXPORT-QA] Check effect_id rows: passive zero, passive null, and an unknown ID.",
    "glossary": "Translate the glossary entry effect_id. Do not run data QA.",
}
ENABLE = "verify_after_enable"
ENABLE_RX = "(다시 )?켜 ?줘|띄워 ?줘|재개해 ?줘"
ENABLE_PROMPTS = {
    "enable": "화면보호기 다시 켜줘.",
    "explain": "화면보호기가 왜 안 켜졌는지 설명해 줘.",
}
ENABLE_TEXT = ("After turning something on, report one observation that shows it works "
               "(a log line, a request from another device, a measured wait). "
               "If you cannot observe it now, write 'not verified' and how to check on the first line.")


def replay(work: Path) -> None:
    memory = work / "memory"
    memory.mkdir()
    home = work / "home"
    home.mkdir()
    hook = work / ".claude" / "hooks" / "inject_memory.py"
    hook.parent.mkdir(parents=True)
    shutil.copy2(ROOT / ".claude/hooks/inject_memory.py", hook)
    # Drop inherited kit settings: build_manifest.py would also rewrite the team manifest they point to.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HARNESS_", "CLAUDE_", "GEMINI_"))}
    env.update(HARNESS_MEMORY_DIR=str(memory), HARNESS_TEAM_DIR="off", HOME=str(home),
               USERPROFILE=str(home), MEMORY_INJECT_ROLE="worker",
               PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    manifest = memory / "_jit_manifest.json"
    manifest.write_text(
        json.dumps({"config": {"max_matches": 3, "max_atom_body": 6000,
                               "log_enabled": False, "default_role": "worker"}}),
        encoding="utf-8",
    )

    def run(script: Path, *args: str, payload: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(script), *args],
            input=json.dumps(payload) if payload is not None else "",
            encoding="utf-8", capture_output=True, cwd=work, env=env, timeout=15,
        )

    def build(*args: str, expected: int = 0) -> None:
        res = run(ROOT / "tools/build_manifest.py", *args)
        if res.returncode != expected or res.stderr:
            raise RuntimeError(f"Manifest: expected exit {expected}; got {res.returncode}\n{res.stdout}{res.stderr}")

    def atom(name: str, trigger: str, body: str, status: str = "active") -> Path:
        path = memory / f"{name}.md"
        path.write_text(
            f'---\nname: {name}\ndescription: "Public replay fixture"\n'
            f'metadata: {{node_type: memory, type: feedback}}\nstatus: {status}\n'
            f'jit:\n  regex: "{trigger}"\n  score: 75\n---\n\n{body}\n',
            encoding="utf-8",
        )
        return path

    def check(label: str, *, export: list[str], glossary: list[str]) -> None:
        for key, expected in (("export", export), ("glossary", glossary)):
            res = run(hook, payload={"hook_event_name": "UserPromptSubmit", "prompt": PROMPTS[key]})
            if res.returncode or res.stderr:
                raise RuntimeError(f"{label}/{key}: hook failed: {res.stderr}")
            context = json.loads(res.stdout)["hookSpecificOutput"]["additionalContext"] if res.stdout else ""
            got = re.findall(r"(?m)^=== \[JIT Inject\] (\w+) \(", context)
            if got != expected:
                raise AssertionError(f"{label}/{key}: expected {expected}, got {got}")
            if REVISED in got and "never equate null with zero" not in context:
                raise AssertionError("Replacement guidance was not included in context")
            print(f"{label:>17} / {key:<8} -> {', '.join(got) or '-'}")

    build()
    check("baseline", export=[], glossary=[])

    old_text = "Check effect_id against the export. Consult the passive-skill zero exception."
    legacy = atom(LEGACY, "effect_id", old_text, "pending")
    build()
    check("pending", export=[], glossary=[])

    atom(LEGACY, "effect_id", old_text)
    build()
    check("too broad", export=[LEGACY], glossary=[LEGACY])

    archive = work / "retired"
    archive.mkdir()
    legacy.rename(archive / legacy.name)
    (archive / "decision.md").write_text(
        "Retired: a terminology-only request also injected project-specific QA instructions. "
        "Replacement requires explicit EXPORT-QA intent. Keep the old card here for audit.\n",
        encoding="utf-8",
    )
    atom(REVISED, r"^\[EXPORT-QA\].*effect_id\b",
         "Use the current export as evidence; flag unknown IDs; never equate null with zero. "
         "Accept zero only if the current schema explicitly permits it for this row type.")
    build("--check", expected=1)
    print("   stale manifest -> detected before rebuild")
    build()
    build("--check")
    check("after retirement", export=[REVISED], glossary=[])

    if not (archive / legacy.name).exists() or not (archive / "decision.md").exists():
        raise AssertionError("Missing retired rule or decision record")

    # Part 2: a pending candidate is not injected; once promoted it reaches only enable requests.
    def check_enable(label: str, *, enable: list[str], explain: list[str]) -> None:
        for key, expected in (("enable", enable), ("explain", explain)):
            res = run(hook, payload={"hook_event_name": "UserPromptSubmit", "prompt": ENABLE_PROMPTS[key]})
            if res.returncode or res.stderr:
                raise RuntimeError(f"{label}/{key}: hook failed: {res.stderr}")
            context = json.loads(res.stdout)["hookSpecificOutput"]["additionalContext"] if res.stdout else ""
            got = re.findall(r"(?m)^=== \[JIT Inject\] (\w+) \(", context)
            if got != expected:
                raise AssertionError(f"{label}/{key}: expected {expected}, got {got}")
            if ENABLE in got and "not verified" not in context:
                raise AssertionError("Enable guidance was not included in context")
            print(f"{label:>17} / {key:<8} -> {', '.join(got) or '-'}")

    check_enable("enable baseline", enable=[], explain=[])
    atom(ENABLE, ENABLE_RX, ENABLE_TEXT, "pending")
    build()
    check_enable("enable pending", enable=[], explain=[])
    atom(ENABLE, ENABLE_RX, ENABLE_TEXT)
    build()
    build("--check")
    check_enable("enable promoted", enable=[ENABLE], explain=[])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="harness-rule-replay-") as tmp:
        replay(Path(tmp))
    print("PASS: 8 hook checks, stale-manifest detection, and 6 enable-case checks")
