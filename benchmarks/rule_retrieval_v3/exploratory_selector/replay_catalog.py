#!/usr/bin/env python3
"""Replay frozen selections through the real optional catalog/fetch CLI.

No model calls, real memory, hook execution or claims about model obedience.
The corpus and predictions are unchanged; extra fetches are rejection controls.
"""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
V3 = HERE.parent
ROOT = V3.parents[1]
HASHES = {
    V3 / "cases.psv": "247869ebd53d674368f340c93ccb218a0ca3069cc74b21d4bea7a6f470f760e5",
    V3 / "rules.json": "b43cb9644b406ab06f9b746dc27c89fb198fdabe8e860dd2ab382198ec54aa16",
    HERE / "predictions.psv": "034797bd84d062b4d14e49a34710491484dbcd5499575dbe2625a007d6c9952f",
    HERE / "rules-descriptions.txt": "ff764fb6f8e01b7c24b7a98df2e2da3f3a4fc9818fe774c72b273ed7a2d0ec3a",
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    for path, digest in HASHES.items():
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, "Frozen file changed: " + path.name)
    rules = json.loads((V3 / "rules.json").read_text(encoding="utf-8"))
    desc = dict(line[2:].split(": ", 1) for line in
                (HERE / "rules-descriptions.txt").read_text(encoding="utf-8").splitlines() if line)
    with (V3 / "cases.psv").open(encoding="utf-8", newline="") as source:
        gold = {r["id"]: set(r["expected"].split(",")) if r["expected"] != "-" else set()
                for r in csv.DictReader(source, delimiter="|")}
    pred = {key: ids.split(",") if ids != "-" else [] for key, ids in
            (line.split("|") for line in (HERE / "predictions.psv").read_text(encoding="utf-8").splitlines())}
    require(gold.keys() == pred.keys() and len(pred) == 72, "Input mismatch")
    with tempfile.TemporaryDirectory(prefix="phk-catalog-replay-") as temp:
        root = Path(temp).resolve()
        mem = root / "memory"
        mem.mkdir()
        rows, bodies = [], {}
        for rule in rules:
            key = rule["id"]
            body = f"---\nname: {key}\nstatus: active\njit:\n  regex: .\n---\n" + rule["body"]
            (mem / (key + ".md")).write_bytes(body.encode("utf-8"))
            bodies[key] = body
            rows.append(dict(name=key, description=desc[key], path=key + ".md", score=rule["score"], regex="."))
        manifest = dict(version=1, atoms=rows, config=dict(max_matches=3, max_atom_body=6000))
        (mem / "_jit_manifest.json").write_bytes(json.dumps(manifest, ensure_ascii=False).encode("utf-8"))

        def run(command, *args):
            proc = subprocess.run([sys.executable, "-B", str(ROOT / "tools/rule_catalog.py"), command,
                                   "--memory-dir", "memory", *args], cwd=root, capture_output=True, timeout=15)
            require(not proc.stderr, "Unexpected CLI stderr")
            out = proc.stdout.decode("utf-8").strip()
            return proc.returncode, json.loads(out), len(out)

        rc, listed, list_chars = run("list")
        require(rc == 0 and listed["omitted_count"] == 0 and
                {r["id"] for r in listed["rules"]} == set(bodies), "Catalog mismatch")
        digest = listed["manifest_sha256"]
        capfails = body_matches = exact = tp = fp = fn = fetch_calls = total_chars = 0
        for key, ids in pred.items():
            if len(ids) > 3:
                rc, err, _ = run("fetch", "--ids", *ids, "--manifest-sha256", digest)
                require(rc == 1 and err == dict(status="error", code="count_limit", rules=[]),
                        "Over-limit request did not fail atomically: " + key)
                capfails += 1
            # Separate, explicit capped replay; never silently truncate CLI fetch.
            selected = ids[:3]
            delivered = set()
            if selected:
                rc, out, n = run("fetch", "--ids", *selected, "--manifest-sha256", digest)
                require(rc == 0 and [r["id"] for r in out["rules"]] == selected, "Fetch mismatch: " + key)
                for rule in out["rules"]:
                    require(rule["body"] == bodies[rule["id"]], "Body mismatch: " + key)
                    body_matches += 1
                delivered = {r["id"] for r in out["rules"]}
                fetch_calls += 1
                total_chars += n
            exact += delivered == gold[key]
            tp += len(delivered & gold[key])
            fp += len(delivered - gold[key])
            fn += len(gold[key] - delivered)
        result = dict(cases=len(pred), catalog_description_chars=list_chars, fetch_calls=fetch_calls,
                      body_matches=body_matches, overcap_atomic_rejections=capfails, fetch_json_chars=total_chars,
                      tp=tp, fp=fp, fn=fn, exact=exact)
        require((fetch_calls, body_matches, capfails, tp, fp, fn, exact) == (51, 75, 6, 75, 0, 6, 66),
                "Frozen replay metrics differ")
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
