"""Integration tests for the public hook entry point; all remotes are disposable local files."""
import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / ".claude/hooks/hub_git_sync.py"


class HubSyncTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        home = root / "home"
        home.mkdir()
        self.work = root / "한글 memory"
        self.remote = root / "origin.git"
        self.state = self.work / ".git/hub_state.json"
        self.env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "COMSPEC",
                                               "TEMP", "TMP", "TMPDIR") if k in os.environ}
        self.env.update(HOME=str(home), USERPROFILE=str(home), HUB_REPO=str(self.work),
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
                        PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        self.git(root, "init", "-q", "--bare", "-b", "main", str(self.remote))
        self.git(root, "init", "-q", "-b", "main", str(self.work))
        self.git(self.work, "config", "user.name", "Fixture")
        self.git(self.work, "config", "user.email", "fixture@example.com")
        self.git(self.work, "remote", "add", "origin", str(self.remote))
        self.edit("initial")
        self.git(self.work, "add", "-A")
        self.git(self.work, "commit", "-qm", "fixture")
        self.git(self.work, "push", "-qu", "origin", "main")
        self.previous = self.head(self.remote)
        self.state.write_text('{"last_push_ok":"previous"}', encoding="utf-8")

    def git(self, cwd, *args):
        return subprocess.run(["git", *args], cwd=cwd, env=self.env, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20).stdout.decode().strip()

    def edit(self, value):
        (self.work / "note.txt").write_text(value, encoding="utf-8")

    def head(self, repo):
        return self.git(repo, "rev-parse", "refs/heads/main")

    def run_hook(self, mode="start", payload=None):
        payload = payload if payload is not None else json.dumps({
            "session_id": "abcdef01-0123", "prompt": "PRIVATE_CONTENT_SENTINEL"})
        p = subprocess.run([sys.executable, "-B", str(HOOK), mode], cwd=self.work, env=self.env,
                           input=payload.encode(), capture_output=True, timeout=30)
        self.assertEqual(p.returncode, 0, "hook must not block the session")
        state_text = self.state.read_text(encoding="utf-8")
        self.assertNotIn("PRIVATE_CONTENT_SENTINEL", state_text + p.stdout.decode() + p.stderr.decode())
        if mode == "start":
            self.context = json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertEqual(json.loads(p.stdout)["hookSpecificOutput"]["hookEventName"], "SessionStart")
        else:
            self.assertEqual(p.stdout, b"")
        return json.loads(state_text)

    def assert_not_backed_up(self, state, reason):
        self.assertIn(reason, state["last_result"])
        self.assertEqual(state["last_push_ok"], "previous")
        self.assertEqual(self.head(self.remote), self.previous)

    def test_nested_repository_with_untracked_file(self):
        sub = self.work / "nested"
        self.git(self.work, "clone", "-q", str(self.remote), str(sub))
        (sub / "scratch").touch()
        self.edit("second")
        self.assertEqual(self.run_hook()["last_result"], "push 성공")
        self.assertEqual(self.git(self.remote, "show", "main:note.txt"), "second")
        self.assertTrue((sub / "scratch").exists())
        self.assertEqual(self.run_hook()["unpushed"], "0")

    def test_nested_tracked_changes_are_reported_and_left_alone(self):
        for name in ("하위", "nested"):
            sub = self.work / name
            self.git(self.work, "clone", "-q", str(self.remote), str(sub))
            (sub / "note.txt").write_bytes(b"inner edit")
        self.edit("parent edit")
        state = self.run_hook()
        self.assertEqual(state["last_result"], "push 성공")
        self.assertEqual(self.git(self.remote, "show", "main:note.txt"), "parent edit")
        self.assertIn("중첩 저장소 2개", self.context)
        self.assertIn("내부 파일 제외", self.context)
        self.assertEqual((sub / "note.txt").read_bytes(), b"inner edit")
        self.assertEqual(self.git(self.remote, "ls-tree", "main").count("160000 commit"), 2)
        self.assertIn("변경 없음", self.run_hook()["last_result"])
        self.assertIn("중첩 저장소 2개", self.context)

    def test_nested_without_first_commit(self):
        self.git(self.work, "init", "-q", "empty")
        (self.work / "empty/notes").touch()
        self.edit("parent edit")
        self.assertEqual(self.run_hook()["last_result"], "push 성공")
        self.assertIn("중첩 저장소 1개", self.context)
        self.assertEqual(self.git(self.remote, "ls-tree", "--name-only", "main"), "note.txt")

    def test_linked_worktree_uses_its_own_state(self):
        parent_state = self.state
        linked = self.work.parent / "linked"
        self.git(self.work, "worktree", "add", "--detach", "-q", str(linked))
        self.work = linked
        self.env["HUB_REPO"] = str(linked)
        self.state = Path(self.git(linked, "rev-parse", "--absolute-git-dir")) / "hub_state.json"
        self.state.write_text("{}", encoding="utf-8")
        self.assertIn("변경 없음", self.run_hook().get("last_result", ""))
        self.assertEqual(json.loads(parent_state.read_text(encoding="utf-8")), {"last_push_ok": "previous"})

    def test_sensitive_names_stop_before_staging(self):
        sub = self.work / "한글"
        sub.mkdir()
        for file in (self.work / ".env", sub / "TOKEN.txt"):
            file.write_bytes(b"PRIVATE_CONTENT_SENTINEL")
            self.assert_not_backed_up(self.run_hook(), "민감")
            self.assertEqual(self.git(self.work, "diff", "--cached", "--name-only"), "")
            file.unlink()
        (self.work / ".gitignore").write_bytes(b".env\n")
        (self.work / ".env").touch()
        self.assertEqual(self.run_hook()["last_result"], "push 성공")

    def test_sensitive_variants_and_public_examples(self):
        check = runpy.run_path(str(HOOK))["sensitive_paths"]
        for name in (".env.local", ".env.production", "tokens.txt", "github_token.txt", "id_rsa",
                     "credentials.json", "secrets.json", "server.pem", "ID_ED25519", "API-TOKEN.TXT"):
            with self.subTest(name=name):
                paths = subprocess.CompletedProcess([], 0, "한글/" + name + "\0")
                self.assertTrue(check(paths))
        secret = self.work / "server.pem"
        secret.touch()
        state = self.run_hook()
        self.assert_not_backed_up(state, "민감")
        self.assertIn(".gitignore", state["last_result"])
        self.assertIn("추적에서", state["last_result"])
        self.assertNotIn("server.pem", state["last_result"])
        secret.unlink()
        allowed = (".env.example", ".env.sample", ".env.template", "id_rsa.pub", ".env.pub",
                   "token.md", "tokenizer_notes.md")
        for name in allowed:
            (self.work / name).touch()
        self.assertEqual(self.run_hook()["last_result"], "push 성공")
        self.assertTrue(set(allowed).issubset(self.git(self.remote, "ls-tree", "--name-only", "main").splitlines()))

    def test_sensitive_pending_history_stops_push(self):
        secret = self.work / "token.txt"
        secret.touch()
        self.git(self.work, "add", "token.txt")
        self.git(self.work, "commit", "-qm", "local only")
        secret.unlink()
        self.assert_not_backed_up(self.run_hook(), "민감")

    def test_clean_remote_is_not_a_new_backup(self):
        self.assert_not_backed_up(self.run_hook(), "변경 없음")

    def test_dirty_push_and_event_id(self):
        self.edit("second")
        state = self.run_hook("end")
        self.assertEqual(state["last_result"], "push 성공")
        self.assertNotEqual(state["last_push_ok"], "previous")
        self.assertEqual(self.git(self.remote, "show", "main:note.txt"), "second")
        message = self.git(self.remote, "log", "-1", "--format=%s")
        self.assertIn(" s:abcdef01", message)
        self.assertNotIn("PRIVATE_CONTENT_SENTINEL", message)

    def test_add_failure_keeps_work_and_evidence(self):
        self.edit("second")
        lock = self.work / ".git/index.lock"
        lock.touch()
        self.assert_not_backed_up(self.run_hook(), "add 실패")
        self.assertTrue(lock.exists())
        self.assertEqual((self.work / "note.txt").read_text(), "second")
        self.assertEqual(self.head(self.work), self.previous)

    def test_commit_failure_does_not_push_or_claim_success(self):
        self.edit("second")
        self.git(self.work, "config", "user.name", "")
        self.assert_not_backed_up(self.run_hook(), "commit 실패")
        self.assertEqual(self.head(self.work), self.previous)
        self.assertEqual(self.git(self.work, "show", ":note.txt"), "second")

    def test_concurrent_lock_does_not_overwrite_state(self):
        lock = self.work / ".git/hub_sync.lock"
        lock.touch()
        self.edit("second")
        self.assertEqual(self.run_hook(), {"last_push_ok": "previous"})
        self.assertEqual(self.head(self.remote), self.previous)
        self.assertTrue(lock.exists())

    def test_offline_then_clean_tree_retries_pending_commit(self):
        self.git(self.work, "remote", "set-url", "origin", str(self.remote.parent / "absent"))
        self.edit("second")
        self.assert_not_backed_up(self.run_hook(payload="{"), "fetch 실패")
        local = self.head(self.work)
        self.assertNotEqual(local, self.previous)
        self.git(self.work, "remote", "set-url", "origin", str(self.remote))
        self.assertEqual(self.run_hook()["last_result"], "push 성공")
        self.assertEqual(self.head(self.remote), local)

    def test_rejected_push_does_not_log_remote_stderr(self):
        hook = self.remote / "hooks/pre-receive"
        hook.write_bytes(b"#!/bin/sh\necho PRIVATE_CONTENT_SENTINEL >&2\nexit 1\n")
        hook.chmod(0o755)
        self.edit("second")
        self.assert_not_backed_up(self.run_hook(), "push 실패")

    def test_dirty_after_commit_does_not_claim_success(self):
        hook = self.work / ".git/hooks/post-commit"
        hook.write_bytes(b"#!/bin/sh\necho later > late.txt\n")
        hook.chmod(0o755)
        self.edit("second")
        self.assert_not_backed_up(self.run_hook(), "작업 트리")
        self.assertTrue((self.work / "late.txt").is_file())

    def test_remote_ahead_is_not_overwritten(self):
        self.edit("remote only")
        self.git(self.work, "commit", "-qam", "other writer")
        self.git(self.work, "push", "-q", "origin", "main")
        local = self.previous
        self.previous = self.head(self.remote)
        self.git(self.work, "checkout", "-q", local)
        self.assert_not_backed_up(self.run_hook(), "모르는 커밋")

    def test_initial_backup_to_empty_remote(self):
        empty = self.remote.parent / "new.git"
        self.git(self.work, "init", "-q", "--bare", "-b", "main", str(empty))
        self.git(self.work, "remote", "remove", "origin")
        self.git(self.work, "remote", "add", "origin", str(empty))
        self.assertEqual(self.run_hook()["last_result"], "push 성공")
        self.assertEqual(self.head(empty), self.previous)


if __name__ == "__main__":
    unittest.main()
