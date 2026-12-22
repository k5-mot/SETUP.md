#!/usr/bin/env python3
"""翻訳レビューの対象の抽出と、レビュー結果の検証および報告書を回帰Testする。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY_ROOT / ".agents" / "skills" / "review-translation" / "main.py"


def text(index: int, label: str, value: str, page: int = 1) -> dict[str, Any]:
    """Docling JSONのtexts要素を作る。"""
    return {
        "self_ref": f"#/texts/{index}",
        "label": label,
        "text": value,
        "prov": [{"page_no": page}],
    }


def document(texts: list[dict[str, Any]], body: list[str], **extra: Any) -> dict:
    """bodyの読み順を指定したDocling JSONを作る。"""
    return {
        "body": {"children": [{"$ref": ref} for ref in body]},
        "texts": texts,
        "groups": extra.get("groups", []),
        "tables": extra.get("tables", []),
    }


SOURCE = document(
    [
        text(0, "section_header", "1. Overview"),
        text(1, "text", "Run  restore --target <name>\nonce a day."),
        text(2, "list_item", "Keep 500 GB free."),
        text(3, "list_item", "Do not upgrade.", page=2),
        text(4, "text", "Bold"),
        text(5, "text", "and plain."),
    ],
    ["#/texts/0", "#/texts/1", "#/groups/0", "#/groups/1", "#/tables/0"],
    groups=[
        {"label": "list", "children": [{"$ref": "#/texts/2"}, {"$ref": "#/texts/3"}]},
        {"label": "inline", "children": [{"$ref": "#/texts/4"}, {"$ref": "#/texts/5"}]},
    ],
    tables=[
        {
            "prov": [{"page_no": 2}],
            "data": {
                "grid": [
                    [{"text": "Item"}, {"text": "Value"}],
                    [{"text": "A|B"}, {"text": "30 days"}],
                ]
            },
        }
    ],
)
TRANSLATION = document(
    [
        text(0, "section_header", "1. 概要"),
        text(1, "text", "restore --target <name>を毎週1回実行する。"),
        text(2, "text", "500 GBを空ける。"),
        text(3, "text", "コラム：補足の説明。"),
    ],
    ["#/texts/0", "#/texts/1", "#/texts/2", "#/texts/3"],
)


def valid_review() -> dict[str, Any]:
    """すべての対象を一度ずつ扱うレビュー結果を作る。"""
    return {
        "groups": [
            {
                "source": ["S0001"],
                "translation": ["T0001"],
                "verdict": "correct",
                "findings": [],
            },
            {
                "source": ["S0002"],
                "translation": ["T0002"],
                "verdict": "issue",
                "findings": [
                    {
                        "category": "number",
                        "severity": "error",
                        "message": "once a dayが毎週1回になっている。",
                        "suggestion": "restore --target <name>を毎日1回実行する。",
                    }
                ],
            },
            {
                "source": ["S0003"],
                "translation": ["T0003"],
                "verdict": "correct",
                "findings": [],
            },
        ],
        "source_only": [
            {"id": "S0004", "reason": "禁止事項がない。"},
            {"id": "S0005", "reason": "文がない。", "severity": "warning"},
            {"id": "S0006", "reason": "表の見出しがない。", "severity": "info"},
            {"id": "S0007", "reason": "表の行がない。", "severity": "info"},
        ],
        "translation_only": [],
    }


class ReviewTranslationTest(unittest.TestCase):
    """segmentsとreportの入出力を検証する。"""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        for name, data in (("en.json", SOURCE), ("ja.json", TRANSLATION)):
            (self.root / name).write_text(json.dumps(data), encoding="utf-8")
        result = self.run_script("segments", "en.json", "ja.json", "-o", "out")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.segments = json.loads(
            (self.root / "out" / "segments.json").read_text("utf-8")
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def report(self, review: dict[str, Any]) -> subprocess.CompletedProcess[str]:
        (self.root / "review.json").write_text(
            json.dumps(review, ensure_ascii=False), encoding="utf-8"
        )
        return self.run_script(
            "report", "out/segments.json", "review.json", "-o", "review.md"
        )

    def test_segments_follow_reading_order_with_groups_and_table_rows(self) -> None:
        source = [
            (s["id"], s["kind"], s["page"], s["text"]) for s in self.segments["source"]
        ]

        self.assertEqual(
            source,
            [
                ("S0001", "section_header", 1, "1. Overview"),
                ("S0002", "text", 1, "Run restore --target <name> once a day."),
                ("S0003", "list_item", 1, "Keep 500 GB free."),
                ("S0004", "list_item", 2, "Do not upgrade."),
                ("S0005", "text", 1, "Bold and plain."),
                ("S0006", "table_row", 2, "Item | Value"),
                ("S0007", "table_row", 2, "A|B | 30 days"),
            ],
        )
        self.assertTrue(
            all(s["section"] == "1. Overview" for s in self.segments["source"])
        )

    def test_translator_notes_are_marked_and_listed(self) -> None:
        notes = [
            s["id"] for s in self.segments["translation"] if s.get("translator_note")
        ]
        markdown = (self.root / "out" / "segments.md").read_text("utf-8")

        self.assertEqual(notes, ["T0004"])
        self.assertIn(
            "- T0004 [p.1 text translator_note] コラム：補足の説明。", markdown
        )

    def test_valid_review_becomes_escaped_report_sorted_by_severity(self) -> None:
        result = self.report(valid_review())

        self.assertEqual(result.returncode, 0, result.stderr)
        report = (self.root / "review.md").read_text("utf-8")
        self.assertIn("| 指摘（error） | 2 |", report)
        self.assertIn("restore --target &lt;name&gt;を毎週1回実行する。", report)
        self.assertIn("A\\|B \\| 30 days", report)
        self.assertIn(
            "| 2 | error | omission | Do not upgrade.（p.2） | （訳なし） |", report
        )
        self.assertLess(report.index("| error |"), report.index("| warning |"))
        self.assertIn("コラム：補足の説明。（p.1） | 訳者による補足のため", report)

    def test_unknown_missing_and_duplicate_ids_are_rejected(self) -> None:
        review = valid_review()
        review["groups"][0]["source"] = ["S0099"]
        review["groups"][2]["translation"] = ["T0002"]
        review["source_only"].pop()

        result = self.report(review)

        self.assertEqual(result.returncode, 1)
        self.assertIn("groups[0].source has unknown id S0099", result.stderr)
        self.assertIn("translation ids used more than once: T0002", result.stderr)
        self.assertIn("source ids not reviewed: S0001, S0007", result.stderr)
        self.assertIn("translation ids not reviewed: T0003", result.stderr)
        self.assertFalse((self.root / "review.md").exists())

    def test_translator_note_cannot_be_reviewed(self) -> None:
        review = valid_review()
        review["translation_only"] = [{"id": "T0004", "reason": "補足"}]

        result = self.report(review)

        self.assertEqual(result.returncode, 1)
        self.assertIn("translation_only[0] has unknown id T0004", result.stderr)

    def test_invalid_values_are_rejected(self) -> None:
        review = valid_review()
        review["groups"][0]["verdict"] = "issue"
        review["groups"][1]["findings"][0].update(
            category="style", severity="high", message=" "
        )
        review["source_only"][0]["severity"] = "critical"

        result = self.report(review)

        self.assertEqual(result.returncode, 1)
        for message in (
            "groups[0] needs findings exactly when verdict is issue",
            "groups[1].findings[0].category must be one of",
            "groups[1].findings[0].severity must be one of",
            "groups[1].findings[0].message is empty",
            "source_only[0].severity must be one of",
        ):
            self.assertIn(message, result.stderr)


if __name__ == "__main__":
    unittest.main()
