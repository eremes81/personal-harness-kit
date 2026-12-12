"""Replay rule promotion and retirement using the kit's actual index and hook."""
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


def replay(work: Path) -> None:
    memory = work / "memory"
    memory.mkdir()
    home = work / "home"
    home.mkdir()
    hook = work / ".claude" / "hooks" / "inject_memory.py"
    hook.parent.mkdir(parents=True)
    shutil.copy2(ROOT / ".claude/hooks/inject_memory.py", hook)
    env = dict(os.environ, HARNESS_MEMORY_DIR=str(memory), HOME=str(home),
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


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="harness-rule-replay-") as tmp:
        replay(Path(tmp))
    print("PASS: 8 hook checks and stale-manifest detection")
