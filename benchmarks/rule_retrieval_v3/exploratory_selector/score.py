#!/usr/bin/env python3
"""Score the frozen ranked ID output from a descriptor-only evaluator; no inference."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE.parent / "cases.psv"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ids(field):
    return [] if field == "-" else field.split(",")


def stats(rows, method):
    tp = fp = fn = exact = negative = negative_fp = 0
    for r in rows:
        gold, pred = set(r["gold"]), set(r[method])
        tp += len(pred & gold)
        fp += len(pred - gold)
        fn += len(gold - pred)
        exact += gold == pred
        negative += not gold
        negative_fp += bool(not gold and pred)
    return dict(queries=len(rows), tp=tp, fp=fp, fn=fn, exact=exact,
                precision=tp / (tp + fp) if tp + fp else None,
                recall=tp / (tp + fn) if tp + fn else None,
                negative_queries=negative, negative_queries_with_fp=negative_fp)


def main():
    control = stats([{"gold": ["a"], "ranked": ["b"]}, {"gold": [], "ranked": ["a"]}], "ranked")
    if (control["tp"], control["fp"], control["fn"], control["exact"]) != (0, 2, 1, 0):
        raise RuntimeError("Incorrect-output control did not fail")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json", required=True, type=Path)
    a = p.parse_args()
    with CASES.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="|"))
    with (HERE / "prompts-only.psv").open(encoding="utf-8", newline="") as f:
        blind = list(csv.DictReader(f, delimiter="|"))
    fields = ("id", "language", "category", "prompt")
    if [{k: r[k] for k in fields} for r in rows] != blind:
        raise ValueError("Prompt-only material differs")
    predicted = [l.split("|") for l in (HERE / "predictions.psv").read_text(encoding="utf-8").splitlines()]
    if [x[0] for x in predicted] != [r["id"] for r in rows] or len(rows) != 72:
        raise ValueError("Prediction IDs differ")
    rules = {l.split(":")[0][2:] for l in (HERE / "rules-descriptions.txt").read_text(encoding="utf-8").splitlines()}
    if len(rules) != 6:
        raise ValueError("Expected six descriptors")
    for r, (_, pred) in zip(rows, predicted):
        r["gold"] = ids(r["expected"])
        r["ranked"] = ids(pred)
        r["top3"] = r["ranked"][:3]
        if not set(r["ranked"]) <= rules or len(r["ranked"]) != len(set(r["ranked"])):
            raise ValueError("Malformed ranked IDs")
    methods = ("ranked", "top3")
    result = dict(case_sha256=sha(CASES), prediction_sha256=sha(HERE / "predictions.psv"),
                  prompt_only_sha256=sha(HERE / "prompts-only.psv"),
                  description_sha256=sha(HERE / "rules-descriptions.txt"),
                  scope="offline ranked IDs; no rule-body context rendering, app execution, model compliance, latency or cost measurement",
                  summary={m: stats(rows, m) for m in methods},
                  by_language={lang: {m: stats([r for r in rows if r["language"] == lang], m) for m in methods}
                               for lang in sorted({r["language"] for r in rows})},
                  rows=rows)
    a.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("Top-3 omissions:", [(r["id"], sorted(set(r["gold"]) - set(r["top3"]))) for r in rows if set(r["gold"]) != set(r["top3"])])


if __name__ == "__main__":
    main()
