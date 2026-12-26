"""CLI contract, negative controls and path-safety tests; synthetic temp projects only."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools/rule_catalog.py"


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # Windows hosted runners may spell the temp parent using a short alias.
        # Canonicalize the trusted fixture root only; never resolve tested escapes.
        self.base = Path(tmp.name).resolve(strict=True)
        self.project = self.base / "한글 project"
        self.mem = self.project / "memory"
        self.mem.mkdir(parents=True)
        self.manifest = self.mem / "_jit_manifest.json"
        self.data = {"version": 1, "config": {"max_matches": 3, "max_atom_body": 6000}, "atoms": []}
        self.add("beta", 60, worker=50)
        self.add("alpha", 30, worker=50)
        self.add("disabled", 100, worker=0, orchestrator=0)
        self.add("manager", 100, worker=0, orchestrator=80)
        self.add("gamma", 40)
        self.env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "TMPDIR") if k in os.environ}
        self.env.update(HOME=str(self.base / "DO_NOT_USE_HOME"), USERPROFILE=str(self.base / "DO_NOT_USE_HOME"),
                        HARNESS_MEMORY_DIR=str(self.base / "DO_NOT_USE_MEMORY"),
                        HARNESS_TEAM_DIR=str(self.base / "DO_NOT_USE_TEAM"), MEMORY_INJECT_ROLE="orchestrator")
        self.write()

    def add(self, name, score=30, body=None, desc=None, **scores):
        body = body or self.rule(name)
        (self.mem / (name + ".md")).write_bytes(body.encode("utf-8"))
        atom = {"name": name, "description": desc or f"descriptor for {name}", "path": name + ".md",
                "score": score, "regex": "."}
        if scores:
            atom["scores"] = scores
        self.data["atoms"].append(atom)
        return atom

    def rule(self, name, content=None, status="active"):
        return (f"---\nname: {name}\nstatus: {status}\njit:\n  regex: .\n---\n"
                + (content if content is not None else "BODY_SENTINEL_" + name))

    def write(self):
        self.manifest.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")

    def run_tool(self, command, *args, mem=None):
        p = subprocess.run([sys.executable, "-B", str(TOOL), command, "--memory-dir",
                            str(mem if mem is not None else self.mem), *args],
                           cwd=self.project, env=self.env, capture_output=True, timeout=10)
        self.assertEqual(p.stderr, b"")
        out = p.stdout.decode("utf-8").strip()
        self.assertNotIn("OUTSIDE_SENTINEL", out)
        self.assertNotIn("LOG_SENTINEL", out)
        self.assertNotIn(str(self.base), out)
        data = json.loads(out)
        return p.returncode, data, out

    def ok(self, command, *args, mem=None):
        rc, result, out = self.run_tool(command, *args, mem=mem)
        self.assertEqual(rc, 0, out)
        return result

    def rejected(self, code, command, *args, mem=None):
        rc, result, out = self.run_tool(command, *args, mem=mem)
        self.assertEqual(rc, 1, out)
        self.assertEqual(result, {"status": "error", "code": code, "rules": []})
        self.assertNotIn("BODY_SENTINEL_", out)

    def test_catalog_uses_manifest_only_and_never_writes(self):
        # Malformed private rule body and log: listing neither opens nor prints them.
        (self.mem / "beta.md").write_bytes(b"\xffBODY_SENTINEL_beta")
        (self.mem / "_injection_log.txt").write_text("LOG_SENTINEL", encoding="utf-8")
        before = {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
        result = self.ok("list")
        self.assertEqual([r["id"] for r in result["rules"]], ["alpha", "beta", "gamma"])
        self.assertTrue(all(set(r) == {"id", "description"} for r in result["rules"]))
        self.assertEqual(result["eligible_count"], 3)
        self.assertNotIn("BODY_SENTINEL_", json.dumps(result))
        self.assertNotIn("regex", json.dumps(result))
        self.assertEqual(before, {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()})

    def test_relative_memory_path(self):
        self.assertEqual(self.ok("list", mem="memory")["eligible_count"], 3)
        self.rejected("unsafe_path", "list", mem="../private")

    def test_role_override_and_manifest_default(self):
        self.assertEqual(self.ok("list")["role"], "worker")
        result = self.ok("list", "--role", "orchestrator")
        self.assertEqual([r["id"] for r in result["rules"]], ["manager", "beta", "gamma", "alpha"])
        self.data["config"]["default_role"] = "orchestrator"
        self.write()
        self.assertEqual(self.ok("list")["role"], "orchestrator")

    def test_budget_exact_and_omissions(self):
        for i in range(10):
            self.add("extra" + str(i), desc="한국어" * 100)
        self.write()
        rc, data, out = self.run_tool("list", "--budget-chars", "600")
        self.assertEqual(rc, 0)
        self.assertLessEqual(len(out), 600)
        self.assertEqual(data["status"], "partial")
        self.assertGreater(data["omitted_count"], 0)
        self.assertEqual(data["omitted_count"] + len(data["rules"]), data["eligible_count"])
        self.assertEqual(data, self.ok("list", "--budget-chars", "600"))
        self.assertTrue(all(len(r["description"]) in (len("descriptor for alpha"), len("descriptor for beta"), 300)
                            for r in data["rules"]))

    def test_fetch_exact_ids_and_order_preserve_files(self):
        before = {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()}
        digest = self.ok("list")["manifest_sha256"]
        result = self.ok("fetch", "--ids", "gamma", "alpha", "--manifest-sha256", digest)
        self.assertEqual([r["id"] for r in result["rules"]], ["gamma", "alpha"])
        self.assertEqual(result["rules"][1]["body"], self.rule("alpha"))
        self.assertNotIn("BODY_SENTINEL_beta", json.dumps(result))
        self.assertEqual(before, {p: p.read_bytes() for p in self.project.rglob("*") if p.is_file()})

    def test_fetch_rejects_stale_manifest(self):
        digest = self.ok("list")["manifest_sha256"]
        self.data["atoms"][0]["description"] = "changed"
        self.write()
        self.rejected("stale_manifest", "fetch", "--ids", "alpha", "--manifest-sha256", digest)

    def test_unindexed_unknown_and_ineligible_ids(self):
        (self.mem / "unlisted.md").write_text(self.rule("unlisted"), encoding="utf-8")
        for name in ("unlisted", "not_present", "manager", "disabled", "Alpha", "../beta", "alpha.md"):
            with self.subTest(name=name):
                self.rejected("unknown_or_ineligible_id", "fetch", "--ids", "alpha", name)

    def test_list_accounts_for_invalid_descriptors_by_reason(self):
        self.assertNotIn("invalid_descriptor_count", self.ok("list"))
        for i, desc in enumerate((None, " ", "x" * 513, "bad\nline", "bad\u3000space")):
            self.add("broken" + str(i))["description"] = desc
        self.add("hidden", worker=0)["description"] = ""
        self.write()
        result = self.ok("list", "--budget-chars", "512")
        self.assertEqual(result["invalid_descriptor_count"], 5)
        self.assertEqual(result["invalid_descriptor_reasons"],
                         {"missing_or_empty": 2, "too_long": 1, "non_printable": 2})
        self.assertEqual(result["eligible_count"], 3)
        self.assertEqual(result["omitted_count"] + len(result["rules"]), 3)
        self.assertNotIn("broken", json.dumps(result))
        self.assertNotIn("invalid_descriptor_count", self.ok("fetch", "--ids", "alpha"))

    def test_invalid_descriptor_is_isolated(self):
        for value in ("a\u3000b", "x" * 513, "", None, "a\nb"):
            with self.subTest(value=value):
                self.data["atoms"][0]["description"] = value
                self.write()
                self.assertEqual(self.ok("fetch", "--ids", "alpha")["rules"][0]["id"], "alpha")
                result = self.ok("list")
                self.assertEqual([r["id"] for r in result["rules"]], ["alpha", "gamma"])
                self.rejected("unknown_or_ineligible_id", "fetch", "--ids", "beta")

    def test_duplicate_selection_and_manifest_names(self):
        self.rejected("duplicate_id", "fetch", "--ids", "alpha", "alpha")
        self.rejected("duplicate_id", "fetch", "--ids", "alpha", "--ids", "alpha")
        self.data["atoms"].append(dict(self.data["atoms"][0]))
        self.write()
        self.rejected("invalid_manifest", "list")

    def test_case_aliases_in_manifest(self):
        self.data["atoms"].append(dict(self.data["atoms"][0], name="BETA", path="BETA.md"))
        self.write()
        self.rejected("invalid_manifest", "list")

    def test_unicode_names_and_normalization_aliases(self):
        self.add("한글_규칙")
        self.add("-rule")
        self.write()
        result = self.ok("fetch", "--ids=-rule", "--ids", "한글_규칙")
        self.assertEqual([r["id"] for r in result["rules"]], ["-rule", "한글_규칙"])
        import unicodedata
        nfd = unicodedata.normalize("NFD", "한글_규칙")
        self.data["atoms"].append(dict(self.data["atoms"][-2], name=nfd, path=nfd + ".md"))
        self.write()
        self.rejected("invalid_manifest", "list")

    def test_count_caps_include_manifest_and_prototype(self):
        self.data["config"]["max_matches"] = 100
        self.write()
        self.rejected("count_limit", "fetch", "--role", "orchestrator", "--ids", "alpha", "beta", "gamma", "manager")
        self.data["config"]["max_matches"] = 1
        self.write()
        self.rejected("count_limit", "fetch", "--ids", "alpha", "beta")
        self.data["config"]["max_matches"] = 0
        self.write()
        self.rejected("count_limit", "fetch", "--ids", "alpha")

    def test_character_limits_exact_boundary_and_no_truncation(self):
        text = self.rule("alpha", content="한" * 400)
        (self.mem / "alpha.md").write_bytes(text.encode("utf-8"))
        self.data["config"]["max_atom_body"] = len(text)
        self.write()
        self.assertEqual(self.ok("fetch", "--ids", "alpha")["rules"][0]["body"], text)
        self.data["config"]["max_atom_body"] -= 1
        self.write()
        self.rejected("rule_too_large", "fetch", "--ids", "alpha")
        self.data["config"]["max_atom_body"] = 999999
        (self.mem / "alpha.md").write_text(self.rule("alpha", content="x" * 6100), encoding="utf-8")
        self.write()
        self.rejected("rule_too_large", "fetch", "--ids", "alpha")

    def test_aggregate_limit_is_atomic_and_counts_escaped_json(self):
        (self.mem / "alpha.md").write_text(self.rule("alpha", content='"\\\n' * 100), encoding="utf-8")
        rc, _, out = self.run_tool("fetch", "--ids", "alpha", "beta")
        self.assertEqual(rc, 0)
        self.rejected("aggregate_limit", "fetch", "--ids", "alpha", "beta", "--budget-chars", str(len(out) - 1))
        rc2, _, out2 = self.run_tool("fetch", "--ids", "alpha", "beta", "--budget-chars", str(len(out)))
        self.assertEqual((rc2, out2), (0, out))

    def test_pending_rule_stale_index_or_wrong_name_not_served(self):
        (self.mem / "beta.md").write_text(self.rule("beta", status="pending"), encoding="utf-8")
        self.rejected("invalid_or_inactive_rule", "fetch", "--ids", "alpha", "beta")
        (self.mem / "beta.md").write_text(self.rule("not-beta"), encoding="utf-8")
        self.rejected("invalid_or_inactive_rule", "fetch", "--ids", "beta")

    def test_malformed_manifest_rejected_without_echo(self):
        cases = ('{"version":1,"atoms":[],"atoms":[]}', "{invalid", '{"version":1,"atoms":[NaN]}',
                 '{"version":2,"atoms":[]}', '{"version":1,"atoms":{}}')
        for content in cases:
            with self.subTest():
                self.manifest.write_text(content, encoding="utf-8")
                self.rejected("invalid_manifest", "list")

    def test_path_escape_and_windows_path_spellings(self):
        for rel in ("../beta.md", "/beta.md", "C:/beta.md", "C:beta.md", "sub/../../beta.md",
                    "a\\beta.md", "a:stream/beta.md", "a//beta.md", "NUL/beta.md", "./beta.md", "beta.txt"):
            with self.subTest(rel=rel):
                self.data["atoms"][0]["path"] = rel
                self.write()
                self.rejected("unsafe_path", "fetch", "--ids", "beta")

    def test_private_memory_dir_outside_project_is_rejected(self):
        other = self.base / "private"
        other.mkdir()
        (other / "_jit_manifest.json").write_text("OUTSIDE_SENTINEL", encoding="utf-8")
        self.rejected("unsafe_path", "list", mem=other)

    def symlink(self, link, target, directory=False):
        try:
            link.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable in this environment")

    def test_rule_symlink_escape_and_nested_symlink(self):
        other = self.base / "private"
        other.mkdir()
        target = other / "beta.md"
        target.write_text("OUTSIDE_SENTINEL", encoding="utf-8")
        rule = self.mem / "beta.md"
        rule.unlink()
        self.symlink(rule, target)
        self.rejected("unsafe_path", "fetch", "--ids", "beta")
        directory = self.mem / "nested"
        self.symlink(directory, other, directory=True)
        self.data["atoms"][0]["path"] = "nested/beta.md"
        self.write()
        self.rejected("unsafe_path", "fetch", "--ids", "beta")

    def test_manifest_symlink_escape(self):
        other = self.base / "outside.json"
        other.write_text("OUTSIDE_SENTINEL", encoding="utf-8")
        self.manifest.unlink()
        self.symlink(self.manifest, other)
        self.rejected("unsafe_path", "list")

    def test_hardlink_rejected(self):
        other = self.base / "private.md"
        other.write_text("OUTSIDE_SENTINEL", encoding="utf-8")
        rule = self.mem / "beta.md"
        rule.unlink()
        try:
            os.link(other, rule)
        except (OSError, NotImplementedError):
            self.skipTest("hardlink creation unavailable in this environment")
        self.rejected("unsafe_path", "fetch", "--ids", "beta")

    def test_no_unselected_file_read(self):
        (self.mem / "beta.md").write_bytes(b"\xff")
        self.assertEqual(self.ok("fetch", "--ids", "gamma")["rules"][0]["body"], self.rule("gamma"))
        self.rejected("invalid_rule", "fetch", "--ids", "beta")


if __name__ == "__main__":
    unittest.main()
