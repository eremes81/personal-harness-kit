#!/usr/bin/env python3
"""Compare frozen v1 and holdout cases at identical retrieval budgets."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
V1 = HERE.parent / "rule_retrieval_v1"
sys.path.insert(0, str(V1))
import run as v1  # v1 files are not modified

BASE = "5f54433fd40cec2b632e1840eb8aa84f7beb98c2"
BASE_HOOK_HASH = "907a2ae21fbd5cf481ed4736a2cbba7c655cf141c65c9f0295cec1397bf02b41"
HOLDOUT_HASH = "5e3b46c6db205f235e6585581ea9607431eb175b502df38a688a13c87c42cf71"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def data():
    rules, train = v1.fixtures()
    holdout_path = HERE / "holdout.psv"
    if sha256(holdout_path.read_bytes()) != HOLDOUT_HASH:
        raise ValueError("Frozen holdout changed")
    with holdout_path.open(encoding="utf-8", newline="") as f:
        holdout = list(csv.DictReader(f, delimiter="|"))
    if [c["id"] for c in holdout] != ["H%02d" % i for i in range(1, 73)]:
        raise ValueError("Wrong holdout IDs")
    if len({c["prompt"].casefold() for c in train + holdout}) != len(train + holdout):
        raise ValueError("Duplicate prompt")
    for c in holdout:
        c["gold"] = [] if c["gold"] == "-" else c["gold"].split(",")
        if set(c["gold"]) - {r["id"] for r in rules} or len(c["gold"]) != len(set(c["gold"])):
            raise ValueError("Bad label: " + c["id"])
    return rules, {"development": train, "holdout": holdout}


def configure(hook, rules, style, candidate, cap=3, body_limit=6000):
    atoms = []
    for r in rules:
        item = {"name": r["id"], "path": r["id"] + ".md", "score": r["score"], "regex": r["regex"]}
        if style in ("aliases", "scoped"):
            item["regex"] = candidate[r["id"]]["regex"]
        if style == "scoped":
            item.update({k: candidate[r["id"]][k] for k in ("intent_regex", "exclude_regex")})
        atoms.append(item)
    manifest = dict(atoms=atoms, config=dict(max_matches=cap, max_atom_body=body_limit, log_enabled=True))
    (hook.memory / "_jit_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")


def report(rows, modes):
    return {"summary": {m: v1.stats(rows, m) for m in modes},
            "by_group": {g: {m: v1.stats([r for r in rows if r["group"] == g], m) for m in modes}
                         for g in sorted(set(r["group"] for r in rows))},
            "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--baseline-hook", type=Path, help="optional original hook file (otherwise git show)")
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    old = args.baseline_hook.read_bytes() if args.baseline_hook else subprocess.check_output(
        ["git", "show", BASE + ":.claude/hooks/inject_memory.py"], cwd=str(REPO))
    if sha256(old) != BASE_HOOK_HASH:
        raise ValueError("Original hook SHA-256 differs from the frozen baseline")
    rules, corpora = data()
    baseline_modes = ["baseline"]
    modes = baseline_modes if args.baseline_only else baseline_modes + ["legacy_on_new", "aliases", "scoped"]
    candidate = {} if args.baseline_only else json.loads((HERE / "candidate.json").read_text(encoding="utf-8"))
    if candidate:
        if set(candidate) != {r["id"] for r in rules}:
            raise ValueError("Candidate rule mismatch")
        for item in candidate.values():
            for v in item.values():
                re.compile(v, re.IGNORECASE)
    result = {"baseline_commit": BASE, "baseline_hook_hash": sha256(old),
              "current_hook_hash": sha256(v1.HOOK.read_bytes()), "holdout_sha256": HOLDOUT_HASH,
              "development_sha256": sha256((V1 / "cases.psv").read_bytes()),
              "rules_sha256": sha256((V1 / "rules.json").read_bytes()),
              "max_matches": 3, "max_atom_body": 6000, "corpora": {}}
    if candidate:
        result["candidate_sha256"] = sha256((HERE / "candidate.json").read_bytes())
    with tempfile.TemporaryDirectory(prefix="phk-v2-") as tmp:
        old_hook = v1.IsolatedHook(Path(tmp) / "original", rules)
        old_hook.script.write_bytes(old)
        new_hook = v1.IsolatedHook(Path(tmp) / "candidate", rules)
        for name, cases in corpora.items():
            rows = [dict(c) for c in cases]
            for mode in modes:
                h = old_hook if mode == "baseline" else new_hook
                style = "legacy" if mode in ("baseline", "legacy_on_new") else mode
                configure(h, rules, style, candidate)
                check = v1.observation(*h.run("Validate effect_id in skill data."), rules)
                if check["delivered"] != ["effect"] or check["logged"] != ["effect"] or h.run("Draw a chair.") != ("", []):
                    raise RuntimeError("Positive/unrelated control failed in " + mode)
                configure(h, rules, style, candidate, body_limit=8)
                cut = v1.observation(*h.run("Validate effect_id in skill data."), rules)
                if cut["delivered"] or cut["log_only"] != ["effect"]:
                    raise RuntimeError("Truncation control failed in " + mode)
                configure(h, rules, style, candidate)
                for row in rows:
                    ctx, log = h.run(row["prompt"])
                    row[mode] = v1.observation(ctx, log, rules)
                    row[mode]["context_sha256"] = sha256(ctx.encode("utf-8"))
                    if mode == "legacy_on_new" and row[mode] != {k: v for k, v in row["baseline"].items() if k not in ("cap_omitted", "gold_cap_omitted")}:
                        raise RuntimeError("Legacy behavior changed for " + row["id"])
                # Re-evaluate with only the match-count cap relaxed to diagnose missed rules.
                # This diagnostic is never used in the scored metrics.
                if mode in ("baseline", "scoped"):
                    configure(h, rules, style, candidate, cap=len(rules))
                    for row in rows:
                        ctx, log = h.run(row["prompt"])
                        unlimited = v1.observation(ctx, log, rules)["delivered"]
                        row[mode]["cap_omitted"] = sorted(set(unlimited) - set(row[mode]["delivered"]))
                        row[mode]["gold_cap_omitted"] = sorted(set(row[mode]["cap_omitted"]) & set(row["gold"]))
            result["corpora"][name] = report(rows, modes)
            # Cap diagnostics add keys to baseline and scoped, not to legacy-on-new.
            for m in modes:
                s = result["corpora"][name]["summary"][m]
                s["gold_cap_omitted"] = (sum(len(row[m]["gold_cap_omitted"]) for row in rows)
                                         if m in ("baseline", "scoped") else None)
                print(name, m, json.dumps(s, ensure_ascii=False))
    args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
