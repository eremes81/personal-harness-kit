import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import frontmatter


class CommentTests(unittest.TestCase):
    def test_schema_example(self):
        sample = (ROOT / "SCHEMA.md").read_text(encoding="utf-8").split("```yaml\n", 1)[1]
        data = frontmatter.parse(sample)
        self.assertEqual(data["jit"]["regex"], "사이드 프로젝트|일정 공유")
        self.assertEqual(data["description"], "가상 프로젝트 — 목표 · 결정 · 진입 파일")

    def test_literal_hashes(self):
        data = frontmatter.parse(
            "---\na: 'a # b' # note\nb: [\"a # b\", C#] # note\n"
            'c: "x\\" # literal" # note\nd: don\'t # note\n---\n')
        self.assertEqual(data, {"a": "a # b", "b": ["a # b", "C#"],
                                "c": 'x\\" # literal', "d": "don't"})
