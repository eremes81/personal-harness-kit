#!/usr/bin/env python3
"""Offline rule-body retrieval benchmark. Python 3.8+, standard library only."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOOK = HERE.parents[1] / ".claude" / "hooks" / "inject_memory.py"
CONTROLS = ("none", "all_uncapped", "jit")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fixtures():
    rules = json.loads((HERE / "rules.json").read_text(encoding="utf-8"))
    with (HERE / "cases.psv").open(encoding="utf-8", newline="") as src:
        cases = list(csv.DictReader(src, delimiter="|"))
    ids = [r["id"] for r in rules]
    require(len(ids) == len(set(ids)) == 6, "Expected six distinct rule identifiers")
    require(all(a["body"] not in b["body"] for a in rules for b in rules if a is not b),
            "Bodies must be distinct and cannot contain another complete body")
    require([c["id"] for c in cases] == ["%03d" % n for n in range(1, 101)], "Expected cases 001–100")
    require(len({c["prompt"].casefold() for c in cases}) == len(cases), "Duplicate prompt")
    for r in rules:
        re.compile(r["regex"])
        require(r["body"] and r["score"] > 0, "Invalid rule: " + r["id"])
    for c in cases:
        c["gold"] = [] if c["gold"] == "-" else c["gold"].split(",")
        require(set(c["gold"]) <= set(ids) and len(c["gold"]) == len(set(c["gold"])),
                "Gold has duplicate or unknown identifiers: " + c["id"])
        require(c["prompt"] and c["group"] and c["language"], "Missing case metadata: " + c["id"])
    return rules, cases


class IsolatedHook:
    def __init__(self, root, rules):
        self.root, self.rules = root, rules
        self.memory = root / "memory"
        self.script = root / ".claude" / "hooks" / HOOK.name
        self.log = self.script.parent / "_injection_log.txt"
        self.script.parent.mkdir(parents=True)
        self.memory.mkdir()
        shutil.copyfile(HOOK, self.script)
        for r in rules:
            (self.memory / (r["id"] + ".md")).write_text(r["body"], encoding="utf-8")
        self.env = {k: os.environ[k] for k in
                    ("PATH", "SystemRoot", "WINDIR", "TMP", "TEMP", "TMPDIR") if k in os.environ}
        self.env.update(HOME=str(root), USERPROFILE=str(root), HARNESS_MEMORY_DIR=str(self.memory),
                        HARNESS_TEAM_DIR="off", HARNESS_INJECTION_LOG="on", MEMORY_INJECT_ROLE="worker",
                        PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")

    def configure(self, all_rules=False, limit=6000):
        atoms = [dict(name=r["id"], path=r["id"] + ".md", score=r["score"],
                      regex="(?s).*" if all_rules else r["regex"]) for r in self.rules]
        cfg = dict(max_matches=len(atoms) if all_rules else 3, max_atom_body=limit, log_enabled=True)
        (self.memory / "_jit_manifest.json").write_text(
            json.dumps(dict(atoms=atoms, config=cfg), ensure_ascii=False), encoding="utf-8")

    def run(self, prompt):
        if self.log.exists():
            self.log.unlink()  # Synthetic per-query log only.
        payload = json.dumps(dict(prompt=prompt, hook_event_name="UserPromptSubmit"), ensure_ascii=False)
        p = subprocess.run([sys.executable, str(self.script)], input=payload.encode("utf-8"),
                           cwd=str(self.root), env=self.env, capture_output=True, timeout=10, check=True)
        raw = p.stdout.decode("utf-8")
        if p.stderr:
            raise RuntimeError(p.stderr.decode("utf-8", "replace"))
        ctx = ""
        if raw:
            event = json.loads(raw)["hookSpecificOutput"]
            if event["hookEventName"] != "UserPromptSubmit" or not isinstance(event["additionalContext"], str):
                raise ValueError("Unexpected hook protocol")
            ctx = event["additionalContext"]
        logged = []
        if self.log.exists():
            log = self.log.read_text(encoding="utf-8").splitlines()
            if len(log) != 1:
                raise ValueError("Expected exactly one per-query log line")
            logged = log[0].split(" | hits: ", 1)[1].split(" | prompt_head:", 1)[0].split()
        return ctx, logged


def observation(ctx, logged, rules):
    # Credit the COMPLETE fixture text, never the wrapper, the log, or a substring of a body.
    delivered = [r["id"] for r in rules if r["body"] in ctx]
    return dict(delivered=delivered, logged=logged, chars=len(ctx),
                log_only=sorted(set(logged) - set(delivered)), body_only=sorted(set(delivered) - set(logged)))


def stats(rows, method):
    tp = fp = fn = exact = chars = clean = negatives = negative_hits = log_only = body_only = 0
    for row in rows:
        v = row[method]
        gold, got = set(row["gold"]), set(v["delivered"])
        tp += len(got & gold)
        fp += len(got - gold)
        fn += len(gold - got)
        exact += (got == gold)
        chars += v["chars"]
        negatives += not gold
        negative_hits += bool(not gold and got)
        clean += not got
        log_only += len(v["log_only"])
        body_only += len(v["body_only"])
    ratio = lambda a, b: a / b if b else None
    return dict(queries=len(rows), tp=tp, fp=fp, fn=fn, precision=ratio(tp, tp + fp),
                recall=ratio(tp, tp + fn), exact=exact, exact_rate=ratio(exact, len(rows)),
                negative_queries=negatives, negative_queries_with_fp=negative_hits,
                negative_query_fp_rate=ratio(negative_hits, negatives), no_bodies=clean,
                context_chars=chars, log_only=log_only, body_only=body_only)


def exercise():
    rules, cases = fixtures()
    with tempfile.TemporaryDirectory(prefix="phk-retrieval-") as tmp:
        hook = IsolatedHook(Path(tmp) / "검증", rules)
        # Get constant load-all context through the same formatter. No cap binds: six fixtures all fit.
        hook.configure(all_rules=True, limit=max(len(r["body"]) for r in rules) + 1)
        full = observation(*hook.run("baseline"), rules)
        if set(full["delivered"]) != {r["id"] for r in rules} or set(full["logged"]) != set(full["delivered"]):
            raise RuntimeError("Full-context control failed; refusing to score")
        none = observation("", [], rules)
        # Integrated corruption control: actual hook truncates the body but emits a header and a hit log.
        hook.configure(limit=8)
        cut = observation(*hook.run("Validate effect_id in the skill table."), rules)
        neg = stats([dict(gold=["effect"], jit=cut)], "jit")
        if cut["logged"] != ["effect"] or cut["log_only"] != ["effect"] or neg["fn"] != 1 or neg["exact"] != 0:
            raise RuntimeError("Negative control did not detect an incomplete rule")
        hook.configure()
        if observation(*hook.run("Validate effect_id in the skill table."), rules)["delivered"] != ["effect"]:
            raise RuntimeError("Positive control failed; refusing to score")
        if hook.run("Draw a chair.") != ("", []):
            raise RuntimeError("Unrelated-prompt control failed")
        rows = []
        for c in cases:
            rows.append(dict(c, none=none, all_uncapped=full,
                             jit=observation(*hook.run(c["prompt"]), rules)))
    result = dict(version=1, queries_completed=len(rows), observable_hook_errors=0, hook_sha256=hashlib.sha256(HOOK.read_bytes()).hexdigest(),
                  fixtures_sha256={p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
                                   for p in ("rules.json", "cases.psv")},
                  corruption_control=dict(observed=cut, fn=neg["fn"], exact=neg["exact"]),
                  summary={m: stats(rows, m) for m in CONTROLS},
                  by_group={g: {m: stats([r for r in rows if r["group"] == g], m) for m in CONTROLS}
                            for g in sorted(set(r["group"] for r in rows))},
                  rows=rows)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, metavar="FILE", help="save all observations and group summaries")
    args = parser.parse_args()
    r = exercise()
    print("Mode          TP   FP   FN   Precision   Recall   Exact      Neg+       Context chars")
    for mode, d in r["summary"].items():
        pct = lambda v: "n/a" if v is None else "%.2f%%" % (v * 100)
        print("{:12} {:3} {:4} {:4} {:>10} {:>8}   {:3}/{:<3}    {:2}/{:<2}    {:12,}".format(
            mode, d["tp"], d["fp"], d["fn"], pct(d["precision"]), pct(d["recall"]), d["exact"], d["queries"],
            d["negative_queries_with_fp"], d["negative_queries"], d["context_chars"]))
    print("Corruption control: hit logged; truncated rule scored absent (FN=1, exact=0).")
    if args.json:
        args.json.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
