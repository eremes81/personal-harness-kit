#!/usr/bin/env python3
"""Frozen rule-domain transfer experiment. Supply the separate author's corpus."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
V1 = HERE.parent / "rule_retrieval_v1"
sys.path.insert(0, str(V1))
import run as v1

MODES = ("none", "all_uncapped", "baseline", "aliases", "scoped")
RULE_HASHES = {
    "specs.md": "ad33ce69fc41ea4f6a410276947684a53f9e77a4e167b3f7f39c47f0fd0d2d42",
    "rules.json": "b43cb9644b406ab06f9b746dc27c89fb198fdabe8e860dd2ab382198ec54aa16",
    "candidate.json": "48928c27f5614b647f38b8ceeb5fae687453d3cf2fc5e0d6d769f0d87c746765",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fetch_cases(path, expected_sha, rules):
    data = path.read_bytes()
    if digest(data) != expected_sha:
        raise ValueError("Corpus SHA-256 mismatch")
    with path.open(encoding="utf-8", newline="") as f:
        parser = csv.DictReader(f, delimiter="|")
        if parser.fieldnames != ["id", "language", "category", "prompt", "expected"]:
            raise ValueError("Unexpected header")
        rows = list(parser)
    if len(rows) != 72 or len({c["id"] for c in rows}) != 72 or len({c["prompt"].casefold() for c in rows}) != 72:
        raise ValueError("Expected 72 unique IDs and prompts")
    names = {r["id"] for r in rules}
    for c in rows:
        if None in c or not all(c.values()) or c["language"].casefold() not in ("en", "ko", "ja"):
            raise ValueError("Unexpected case data: " + str(c.get("id")))
        c["gold"] = [] if c["expected"] == "-" else [s.strip() for s in c["expected"].split(",")]
        if not set(c["gold"]) <= names or len(set(c["gold"])) != len(c["gold"]):
            raise ValueError("Invalid expected IDs: " + c["id"])
    return rows


def configure(hook, rules, mode, candidate, cap=3, cutoff=6000):
    atoms = []
    for r in rules:
        a = dict(name=r["id"], path=r["id"] + ".md", regex=r["regex"], score=r["score"])
        if mode == "all_uncapped":
            a["regex"] = "(?s).*"
        if mode in ("aliases", "scoped"):
            a["regex"] = candidate[r["id"]]["regex"]
        if mode == "scoped":
            a.update({k: candidate[r["id"]][k] for k in ("intent_regex", "exclude_regex")})
        atoms.append(a)
    cfg = dict(max_matches=cap, max_atom_body=cutoff, log_enabled=True, default_role="worker")
    (hook.memory / "_jit_manifest.json").write_text(
        json.dumps(dict(atoms=atoms, config=cfg), ensure_ascii=False), encoding="utf-8")


def obs(hook, text, rules):
    ctx, log = hook.run(text)
    r = v1.observation(ctx, log, rules)
    r["context_sha256"] = digest(ctx.encode("utf-8"))
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", required=True, type=Path)
    parser.add_argument("--cases-sha256", required=True)
    parser.add_argument("--json", required=True, type=Path)
    args = parser.parse_args()
    if any(digest((HERE / p).read_bytes()) != h for p, h in RULE_HASHES.items()):
        raise ValueError("Frozen rule bundle changed")
    rules = json.loads((HERE / "rules.json").read_text(encoding="utf-8"))
    candidate = json.loads((HERE / "candidate.json").read_text(encoding="utf-8"))
    names = {r["id"] for r in rules}
    if len(rules) != 6 or names != set(candidate) or len({r["body"] for r in rules}) != 6:
        raise ValueError("Invalid rule bundle")
    for r in rules:
        re.compile(r["regex"], re.IGNORECASE)
        for key in ("regex", "intent_regex", "exclude_regex"):
            re.compile(candidate[r["id"]][key], re.IGNORECASE)
    rows = fetch_cases(args.cases, args.cases_sha256, rules)
    with tempfile.TemporaryDirectory(prefix="phk-v3-") as tmp:
        hook = v1.IsolatedHook(Path(tmp) / "검증", rules)
        # Protocol checks for always-match synthetic config, not scored prompts.
        configure(hook, rules, "all_uncapped", candidate, cap=6)
        full = obs(hook, "control", rules)
        if set(full["delivered"]) != names or set(full["logged"]) != names:
            raise RuntimeError("Full delivery control failed")
        configure(hook, rules, "all_uncapped", candidate, cap=6, cutoff=8)
        cut = obs(hook, "control", rules)
        if cut["delivered"] or set(cut["log_only"]) != names:
            raise RuntimeError("Truncation negative control failed")
        none = v1.observation("", [], rules)
        for row in rows:
            row["none"] = none
            row["all_uncapped"] = full
        for mode in ("baseline", "aliases", "scoped"):
            configure(hook, rules, mode, candidate)
            for row in rows:
                row[mode] = obs(hook, row["prompt"], rules)
            configure(hook, rules, mode, candidate, cap=6)
            for row in rows:
                uncap = obs(hook, row["prompt"], rules)["delivered"]
                row[mode]["gold_cap_omitted"] = sorted((set(uncap) - set(row[mode]["delivered"])) & set(row["gold"]))
    def summaries(items):
        s = {m: v1.stats(items, m) for m in MODES}
        for m in ("baseline", "aliases", "scoped"):
            s[m]["gold_cap_omitted"] = sum(len(c[m]["gold_cap_omitted"]) for c in items)
        return s
    report = dict(cases_sha256=args.cases_sha256, rule_hashes=RULE_HASHES,
        hook_sha256=digest(v1.HOOK.read_bytes()), max_matches=3, max_atom_body=6000,
        corruption_control=cut, summary=summaries(rows),
        by_language={g: summaries([c for c in rows if c["language"] == g]) for g in sorted({c["language"] for c in rows})},
        by_category={g: summaries([c for c in rows if c["category"] == g]) for g in sorted({c["category"] for c in rows})},
        rows=rows)
    args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for m, stats in report["summary"].items():
        print(m, json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
