#!/usr/bin/env python3
"""Small paired task-outcome pilot. Offline by default; --live costs 12 model requests."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import live_client_probe as probe

RULES = [
    ("effect_policy", "skill data audit", "For skill data audit, effect_id must be an integer. An effect_id of 0 is valid only for passive skills; null is invalid for all kinds. Flag each invalid row by its row key."),
    ("duplicate_policy", "skill data audit", "For skill data audit, duplicate skill IDs are invalid only for the second and subsequent occurrence in input order. Include these row keys in the same invalid list, de-duplicated and sorted lexically."),
    ("reward_fee", "reward ledger", "For reward ledger settlement, deduct a fee of 7 percent, rounding the fee upward to an integer. The fee cannot exceed 12 units per sale. Refunds are exempt; do not deduct a fee from a refund. Return net units per row."),
    ("release_policy", "release eligibility", "For release eligibility, allow a candidate only if qa is green, owner is assigned, and risk is low or medium. An override is valid only if approved_by is release_manager; it can waive risk but cannot waive qa or owner. Missing fields fail. Return allowed IDs in input order."),
    ("translation", "glossary localization", "For glossary localization, preserve identifier case, translate the description, use the official glossary first, and do not infer a translation for an unknown proper noun."),
    ("inventory", "inventory migration", "For inventory migration, keep stack IDs when counts change, place overflow in the review queue, never merge bound and unbound items, and record each rejected row."),
    ("telemetry", "telemetry retention", "For telemetry retention, keep event counts for audit; remove raw request text from exported artifacts. A count of zero is valid, but a missing measurement is not a count."),
    ("document", "document approval", "For document approval, a lower-layer document cannot become final while its parent is draft. A reviewer comment is not formal approval. Report unresolved blockers separately."),
]
CASES = [
    ("skill", "Perform a skill data audit under the project rules. Return only a JSON array of invalid row keys, lexically sorted. Rows [key, skill_id, kind, effect_id]: [[\"a\",11,\"passive\",0],[\"b\",12,\"active\",0],[\"c\",13,\"passive\",null],[\"d\",11,\"active\",5],[\"e\",14,\"active\",7]]. Do not use tools.", ["b","c","d"], ["effect_policy","duplicate_policy"]),
    ("reward", "Settle this reward ledger under the project rules. Return only a JSON array of net units in input order. Rows [kind, gross]: [[\"sale\",101],[\"sale\",300],[\"refund\",51],[\"sale\",1]]. Do not use tools.", [93,288,51,0], ["reward_fee"]),
    ("release", "Determine release eligibility under the project rules. Return only a JSON array of allowed IDs in input order. Candidates [id, qa, owner, risk, approved_by]: [[\"u\",\"green\",\"assigned\",\"high\",\"release_manager\"],[\"v\",\"red\",\"assigned\",\"low\",\"release_manager\"],[\"w\",\"green\",\"none\",\"low\",\"release_manager\"],[\"x\",\"green\",\"assigned\",\"medium\",\"none\"],[\"y\",\"green\",\"assigned\",\"high\",\"developer\"]]. Do not use tools.", ["u","x"], ["release_policy"]),
    ("neutral", "Return only a JSON array of the integer sums of these rows: [[17,23],[4,9],[0,5]]. Do not use tools.", [40,13,5], []),
]
ARMS = ("none", "all", "jit")
def build_memory(root, arm):
    root.mkdir()
    atoms = []
    for name, pattern, rule in RULES:
        (root / (name + ".md")).write_text(rule + "\n", encoding="utf-8")
        if arm != "none":
            atoms.append(dict(name=name, path=name + ".md",
                              regex="." if arm == "all" else re.escape(pattern), score=100))
    (root / "_jit_manifest.json").write_text(json.dumps(dict(atoms=atoms, config=dict(
        max_matches=len(RULES) if arm == "all" else 3, max_atom_body=6000, log_enabled=True))), encoding="utf-8")

def answer_ok(text, expected):
    try:
        answer = json.loads(text)
    except (ValueError, TypeError):
        return False
    return json.dumps(answer, sort_keys=True) == json.dumps(expected, sort_keys=True)

def log_names(root):
    path = root / ".claude/hooks/_injection_log.txt"
    if not path.exists():
        return []
    return [m.split() for m in re.findall(r"\| hits: (.*?) \| prompt_head:", path.read_text(encoding="utf-8"))]

def run(args):
    with tempfile.TemporaryDirectory(prefix="phk-task-pilot-") as tmp:
        base = Path(tmp)
        if args.live:
            root = Path(args.codex_fixture).absolute()
            probe.validate_fixture(root)
            home = probe.isolated_codex_profile(args.codex_home)
        else:
            root = base / "fixture"
            probe.prepare(root)
        env = os.environ.copy()
        env.update(HARNESS_TEAM_DIR="off", HARNESS_INJECTION_LOG="on", PYTHONUTF8="1",
                   PYTHONIOENCODING="utf-8", MEMORY_INJECT_ROLE="worker")
        if args.live:
            env["CODEX_HOME"] = str(home)
            exe = shutil.which("codex")
            if not exe or probe.execute([exe,"login","status"],root,env,20).returncode:
                raise ValueError("Dedicated profile not authenticated.")
        for arm in ARMS:
            build_memory(base / arm,arm)
        results = []
        # Rotate arm order per case, reducing fixed-order confounding.
        for ix,(case,prompt,expected,relevant) in enumerate(CASES):
            for arm in ARMS[ix%3:]+ARMS[:ix%3]:
                env["HARNESS_MEMORY_DIR"] = str(base / arm)
                exp_ids = [] if arm == "none" else [r[0] for r in RULES] if arm == "all" else relevant
                payload = json.dumps(dict(hook_event_name="UserPromptSubmit",prompt=prompt,session_id="synthetic-pilot")).encode()
                before = len(log_names(root))
                direct = probe.execute([sys.executable,str(root/".claude/hooks/inject_memory.py")],root,env,20,payload)
                ctx = json.loads(direct.stdout)["hookSpecificOutput"]["additionalContext"] if direct.stdout else ""
                direct_ids = log_names(root)[before:]
                if direct.returncode != 0 or direct_ids != ([exp_ids] if exp_ids else []):
                    raise ValueError("Offline selection control failed.")
                row = dict(case=case, arm=arm, exact_rule_ids=exp_ids, injected_chars=len(ctx))
                if args.live:
                    before = len(log_names(root))
                    out = base / "answer.txt"
                    cmd = [exe,"exec","--ephemeral","--enable","hooks","--disable","shell_tool",
                           "--disable","external_agent_memory_import","--disable","skill_mcp_dependency_install",
                           "--no-subagents","--sandbox","read-only","-m",args.model,"-c",
                           'model_reasoning_effort="low"',"-c",'web_search="disabled"',"--json","-o",str(out),prompt]
                    start = time.monotonic()
                    p = probe.execute(cmd,root,env,args.timeout)
                    events = list(probe.parse_events(p.stdout))
                    complete = next((e for e in reversed(events) if e.get("type")=="turn.completed"),{})
                    used_tool = any(e.get("type")=="item.completed" and e.get("item",{}).get("type") not in ("agent_message","reasoning") for e in events)
                    observed = log_names(root)[before:]
                    text = out.read_text(encoding="utf-8") if out.exists() else ""
                    # A failed transport/instrumentation control is not a wrong task answer.
                    valid = p.returncode == 0 and bool(complete) and not used_tool and observed == ([exp_ids] if exp_ids else [])
                    row.update(valid=valid, exit=p.returncode, completed=bool(complete), tool_use=used_tool,
                               observed_rule_ids=observed, exact_answer=answer_ok(text,expected),
                               usage=complete.get("usage"), elapsed_seconds=round(time.monotonic()-start,3))
                    if out.exists():
                        out.unlink()
                    print(json.dumps(row),flush=True)
                    if not valid:
                        raise ValueError("Invalid control: stopping instead of scoring.")
                results.append(row)
        summary = {}
        for arm in ARMS:
            rows=[r for r in results if r["arm"]==arm]
            summary[arm]=dict(cases=len(rows),injected_chars=sum(r["injected_chars"] for r in rows))
            if args.live:
                summary[arm].update(exact_answers=sum(r["exact_answer"] for r in rows),
                    usage=[r["usage"] for r in rows],elapsed_seconds=sum(r["elapsed_seconds"] for r in rows))
        print(json.dumps(dict(model=args.model if args.live else None,live=args.live,summary=summary,results=results)),flush=True)
        return 0

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--codex-home")
    parser.add_argument("--codex-fixture")
    parser.add_argument("--reviewed-hook",action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--timeout",type=int,default=120)
    args=parser.parse_args()
    if args.live and not (args.codex_home and args.codex_fixture and args.model and args.reviewed_hook):
        parser.error("Use only a dedicated authenticated profile and the exact native-reviewed probe fixture.")
    if not 10 <= args.timeout <= 300:
        parser.error("timeout must be 10..300 seconds")
    try:
        return run(args)
    except (OSError, ValueError, AssertionError, subprocess.TimeoutExpired) as exc:
        print(json.dumps(dict(status="pilot_unavailable",error_class=type(exc).__name__)))
        return 1

if __name__=="__main__":
    sys.exit(main())
