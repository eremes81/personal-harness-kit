#!/usr/bin/env python3
"""Opt-in descriptor catalog and exact-ID rule fetch. No agent calls, writes or path fallback."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import ntpath
import re
import stat
import sys
import unicodedata
from pathlib import Path, PurePosixPath, PureWindowsPath

sys.dont_write_bytecode = True
import frontmatter  # noqa: E402

MANIFEST = "_jit_manifest.json"
ROLES = ("worker", "orchestrator")
ID = re.compile(r"[\w-]{1,128}")
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_DESCRIPTOR_CHARS = 512
MAX_RULE_CHARS = 6000
MAX_FETCH_COUNT = 3
MAX_OUTPUT_CHARS = 24000


class CatalogError(Exception):
    """Only fixed, non-sensitive error codes are allowed in CLI output."""


def fail(code):
    raise CatalogError(code)


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def link_or_reparse(path):
    # Windows junctions/reparse points and symlinks are refused, not followed.
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


def scoped(base, path, *, directory=False):
    """Ensure an existing real file/directory is within base, with no link traversal."""
    try:
        parts = path.absolute().relative_to(base).parts
        if not parts or ".." in parts:
            fail("unsafe_path")
        for i in range(1, len(parts) + 1):
            if link_or_reparse(base.joinpath(*parts[:i])):
                fail("unsafe_path")
        path.resolve(strict=True).relative_to(base)
        info = path.stat()
        if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
            fail("unsafe_path")
        if not directory and info.st_nlink > 1:
            fail("unsafe_path")  # refuse hard links to files outside the scope, too
        return path
    except (ValueError, RuntimeError):
        fail("unsafe_path")
    except OSError:
        fail("missing_or_unreadable_file")


def reserved_windows_path(part):
    # Python 3.13 introduces ntpath.isreserved and deprecates PurePath.is_reserved.
    # Keep Windows device-name checks on every host, including Python 3.8.
    checker = getattr(ntpath, "isreserved", None)
    return checker(part) if checker is not None else PureWindowsPath(part).is_reserved()


def atom_path(mem, rel, name):
    # PHK's project manifest uses POSIX relative paths. Reject Windows drive/UNC,
    # traversal, devices, alternate data streams and ambiguous path spellings on every OS.
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or "\0" in rel:
        fail("unsafe_path")
    posix = PurePosixPath(rel)
    win = PureWindowsPath(rel)
    if (posix.is_absolute() or win.drive or win.root or posix.as_posix() != rel
            or any(p in (".", "..") or p.endswith((".", " ")) or not p.isprintable()
                   or any(ch in p for ch in '<>"|?*') or reserved_windows_path(p)
                   for p in posix.parts)
            or posix.name != name + ".md" or name.upper() in ("MEMORY", "README", "INDEX")):
        fail("unsafe_path")
    return mem.joinpath(*posix.parts)


def read_limited(path, max_bytes, oversize):
    with path.open("rb") as f:
        raw = f.read(max_bytes + 1)
    if len(raw) > max_bytes:
        fail(oversize)
    return raw


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail("invalid_manifest")
        result[key] = value
    return result


def finite_score(value):
    try:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            fail("invalid_manifest")
    except OverflowError:
        fail("invalid_manifest")
    return value


def config_limit(config, key, default):
    value = config.get(key, default)
    if type(value) is not int or value < 0:
        fail("invalid_manifest")
    return min(value, default)


def load_catalog(mem, role):
    raw = read_limited(scoped(mem, mem / MANIFEST), MAX_MANIFEST_BYTES, "manifest_too_large")
    try:
        manifest = json.loads(raw, object_pairs_hook=unique_object,
                              parse_constant=lambda _: fail("invalid_manifest"))
    except (ValueError, RecursionError):
        fail("invalid_manifest")
    if (not isinstance(manifest, dict) or not isinstance(manifest.get("atoms"), list)
            or isinstance(manifest.get("version"), bool) or manifest.get("version") not in (1, "1.0")):
        fail("invalid_manifest")
    config = manifest.get("config", {})
    if not isinstance(config, dict):
        fail("invalid_manifest")
    default_role = config.get("default_role", "worker")
    if default_role not in ROLES:
        fail("invalid_manifest")
    role = role or default_role
    count = config_limit(config, "max_matches", MAX_FETCH_COUNT)
    chars = config_limit(config, "max_atom_body", MAX_RULE_CHARS)
    eligible, seen, invalid = {}, set(), {}
    for entry in manifest["atoms"]:
        if not isinstance(entry, dict):
            fail("invalid_manifest")
        name, description = entry.get("name"), entry.get("description")
        if (not isinstance(name, str) or not ID.fullmatch(name) or unicodedata.normalize("NFC", name.casefold()) in seen):
            fail("invalid_manifest")
        seen.add(unicodedata.normalize("NFC", name.casefold()))
        # Validate path *syntax* in the entire index, without reading rule files.
        # Physical containment and file metadata are checked only for selected IDs.
        path = atom_path(mem, entry.get("path"), name)
        score = finite_score(entry.get("score"))
        scores = entry.get("scores", {})
        if not isinstance(scores, dict) or any(k not in ROLES for k in scores):
            fail("invalid_manifest")
        for val in scores.values():
            finite_score(val)
        score = scores.get(role, score)
        # A bad descriptor disables only its rule. Keep validating IDs, paths and scores globally.
        if score <= 0:
            continue
        if not isinstance(description, str) or not description.strip():
            reason = "missing_or_empty"
        elif len(description) > MAX_DESCRIPTOR_CHARS:
            reason = "too_long"
        elif not description.isprintable():
            reason = "non_printable"
        else:
            eligible[name] = (score, description, path)
            continue
        invalid[reason] = invalid.get(reason, 0) + 1
    return eligible, role, count, chars, hashlib.sha256(raw).hexdigest(), invalid


def list_rules(eligible, role, count, chars, digest, budget, invalid):
    rows = []
    result = {
        "status": "ok",
        "role": role,
        "manifest_sha256": digest,
        "eligible_count": len(eligible),
        "omitted_count": len(eligible),
        "max_fetch_count": count,
        "max_rule_chars": chars,
        "rules": rows,
    }
    # Budget omissions and descriptor errors are separate. Keep valid catalogs byte-identical.
    if invalid:
        result["invalid_descriptor_count"] = sum(invalid.values())
        result["invalid_descriptor_reasons"] = invalid
    # Include the complete JSON envelope in the budget. No partial descriptors.
    # A prefix in descending role-score / ID order makes truncation deterministic.
    for name, (_, desc, _) in sorted(eligible.items(), key=lambda e: (-e[1][0], e[0])):
        rows.append({"id": name, "description": desc})
        result["omitted_count"] -= 1
        result["status"] = "partial" if result["omitted_count"] else "ok"
        if len(encode(result)) > budget:
            rows.pop()
            result["omitted_count"] += 1
            break
    result["status"] = "partial" if result["omitted_count"] else "ok"
    return result


def fetch_rules(mem, eligible, role, count, chars, digest, ids, budget, expected_digest):
    if expected_digest is not None and expected_digest != digest:
        fail("stale_manifest")
    if len(set(ids)) != len(ids):
        fail("duplicate_id")
    if len(ids) > count:
        fail("count_limit")
    if any(name not in eligible for name in ids):
        fail("unknown_or_ineligible_id")
    rows = []
    # Prevalidate every selected path before reading rule content.
    selected = [scoped(mem, eligible[name][2]) for name in ids]
    for name, path in zip(ids, selected):
        raw = read_limited(path, 4 * chars, "rule_too_large")
        try:
            text = raw.decode("utf-8")
        except UnicodeError:
            fail("invalid_rule")
        if len(text) > chars:
            fail("rule_too_large")
        # A stale index must not revive a pending rule or serve an unrelated file.
        meta = frontmatter.parse(text)
        jit = meta.get("jit") if isinstance(meta, dict) else None
        if (not meta or meta.get("name") != name or meta.get("status", "")
                not in ("", "active") or not isinstance(jit, dict) or not jit
                or not (jit.get("regex") or meta.get("keywords"))):
            fail("invalid_or_inactive_rule")
        rows.append({"id": name, "body": text})
    result = {"status": "ok", "role": role, "manifest_sha256": digest, "rules": rows}
    if len(encode(result)) > budget:
        fail("aggregate_limit")
    return result


def bounded(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected integer character budget") from None
    if not 512 <= number <= MAX_OUTPUT_CHARS:
        raise argparse.ArgumentTypeError("budget must be 512..24000")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command, default in (("list", 6000), ("fetch", 18000)):
        p = sub.add_parser(command)
        p.add_argument("--memory-dir", required=True, help="explicit directory below current project root")
        p.add_argument("--role", choices=ROLES, help="override manifest's default role")
        p.add_argument("--budget-chars", type=bounded, default=default, help="complete JSON character budget")
        if command == "fetch":
            p.add_argument("--ids", nargs="+", action="append", required=True, help="exact indexed rule IDs (repeatable)")
            p.add_argument("--manifest-sha256", help="reject if manifest changed since listing")
    args = parser.parse_args()
    try:
        base = Path.cwd().resolve(strict=True)
        requested = Path(args.memory_dir)
        # Anchor relative requests at the canonical project root, not an alias
        # spelling of the current directory. Absolute paths remain strict.
        if not requested.is_absolute():
            if requested.anchor:
                fail("unsafe_path")
            requested = base / requested
        mem = scoped(base, requested, directory=True)
        eligible, role, count, chars, digest, invalid = load_catalog(mem, args.role)
        if args.command == "list":
            result = list_rules(eligible, role, count, chars, digest, args.budget_chars, invalid)
        else:
            ids = [name for group in args.ids for name in group]
            result = fetch_rules(mem, eligible, role, count, chars, digest, ids, args.budget_chars,
                                 args.manifest_sha256)
        out = encode(result)
        if len(out) > args.budget_chars:
            fail("aggregate_limit")
        rc = 0
    except CatalogError as e:
        out, rc = encode({"status": "error", "code": str(e), "rules": []}), 1
    except (OSError, RuntimeError, UnicodeError, ValueError, TypeError):
        out, rc = encode({"status": "error", "code": "read_or_parse_error", "rules": []}), 1
    sys.stdout.buffer.write(out.encode("utf-8") + b"\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())
