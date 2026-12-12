#!/usr/bin/env python3
"""verify-gate (2) deterministic gate.

AI output values (numbers, IDs, dates, quotes) are grep-matched against the
source text, character by character, to confirm they actually exist there.

Design principle: the gate never blocks the flow.
  - value not found in source = FAIL  (AI may have fabricated it -> signal a human)
  - gate itself fails (cannot read file, etc.) = REVIEW (unverified, human checks)
    -> never auto-approve unverified output
  - process exit code is always 0 (does not stop the pipeline)

The verdict is carried on stdout summary lines (PASS / FAIL / REVIEW counts),
not via exit code, so a failed check never halts an automation pipeline.
"""
import argparse
import re
import sys
import unicodedata


def normalize(text: str) -> str:
    """Absorb full/half-width, unicode-compat, and whitespace differences."""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace(" ", " ")          # non-breaking space
    text = re.sub(r"\s+", " ", text)            # collapse whitespace
    return text.strip()


def load_source(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def load_claims(path: str) -> list:
    out = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            v = line.strip()
            if v and not v.startswith("#"):
                out.append(v)
    return out


def check(value: str, source_norm: str) -> bool:
    return normalize(value) in source_norm


def main() -> int:
    ap = argparse.ArgumentParser(description="verify-gate deterministic grep gate")
    ap.add_argument("--source", required=True, help="source text/markdown file")
    ap.add_argument("--claims", help="file of values to verify (one per line, # comments allowed)")
    ap.add_argument("values", nargs="*", help="values to verify (direct args)")
    args = ap.parse_args()

    # --- if the gate itself fails -> REVIEW (no auto-approve, no blocking) ---
    try:
        source_norm = normalize(load_source(args.source))
    except Exception as e:
        print("REVIEW  gate failed: cannot read source ({}) -> human check needed".format(e))
        print("RESULT pass=0 fail=0 review=ALL  (unverified - no auto-approve)")
        return 0

    claims = list(args.values)
    if args.claims:
        try:
            claims += load_claims(args.claims)
        except Exception as e:
            print("REVIEW  gate failed: cannot read claims file ({}) -> human check".format(e))
            print("RESULT pass=0 fail=0 review=ALL")
            return 0

    if not claims:
        print("REVIEW  no values to verify -> human check")
        print("RESULT pass=0 fail=0 review=ALL")
        return 0

    n_pass = n_fail = 0
    for v in claims:
        if check(v, source_norm):
            print("PASS    {!r}  exists in source".format(v))
            n_pass += 1
        else:
            print("FAIL    {!r}  not in source - AI may have added it, send back to step 1".format(v))
            n_fail += 1

    verdict = "ALL PASS" if n_fail == 0 else "{} FAIL -> re-request".format(n_fail)
    print("RESULT pass={} fail={} review=0  ({})".format(n_pass, n_fail, verdict))
    return 0   # FAIL still exits 0: signal via stdout, flow controlled by human


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        # last net: any exception must not block the flow
        print("REVIEW  gate exception: {} -> human check".format(e))
        print("RESULT pass=0 fail=0 review=ALL")
        sys.exit(0)
