#!/usr/bin/env python3
"""OneNoteのページXMLをGFMへ変換する規則を回帰Testする。"""

from __future__ import annotations

import base64
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY_ROOT / ".agents" / "skills" / "onenote2markdown" / "main.py"
SPEC = importlib.util.spec_from_file_location("onenote2markdown", SCRIPT)
assert SPEC is not None
assert SPEC.loader is not None
onenote2markdown = importlib.util.module_from_spec(SPEC)
# dataclassが定義元のModuleを参照するため、実行前にsys.modulesへ登録する。
sys.modules["onenote2markdown"] = onenote2markdown
SPEC.loader.exec_module(onenote2markdown)

NS = "http://schemas.microsoft.com/office/onenote/2013/onenote"
PNG = base64.b64encode(b"\x89PNG\r\n\x1a\nfake").decode("ascii")


def oe(text: str, style: int = 1, extra: str = "", children: str = "") -> str:
    """1段落のOEを作る。childrenは子のOEを並べたXML。"""
    child_xml = f"<one:OEChildren>{children}</one:OEChildren>" if children else ""
    return (
        f'<one:OE quickStyleIndex="{style}">{extra}'
        f"<one:T><![CDATA[{text}]]></one:T>{child_xml}</one:OE>"
    )


def box(content: str, shading: str) -> str:
    """1セルの表を作る。"""
    return (
        "<one:OE><one:Table><one:Row>"
        f'<one:Cell shadingColor="{shading}"><one:OEChildren>{content}'
        "</one:OEChildren></one:Cell></one:Row></one:Table></one:OE>"
    )


def page(body: str) -> str:
    """スタイル定義とタイトルを持つページXMLを作る。"""
    return (
        f'<one:Page xmlns:one="{NS}" name="ページ">'
        '<one:QuickStyleDef index="0" name="PageTitle"/>'
        '<one:QuickStyleDef index="1" name="p"/>'
        '<one:QuickStyleDef index="2" name="h1"/>'
        '<one:QuickStyleDef index="3" name="code"/>'
        '<one:QuickStyleDef index="4" name="h2"/>'
        '<one:Title><one:OE quickStyleIndex="0"><one:T><![CDATA[<span style=\'font-family:"Segoe UI Emoji"\'>&#128640;</span> 題名]]></one:T></one:OE></one:Title>'
        f"<one:Outline><one:OEChildren>{body}</one:OEChildren></one:Outline>"
        "</one:Page>"
    )


BULLET = '<one:List><one:Bullet bullet="2"/></one:List>'


def number(text: str) -> str:
    """OneNoteが表示中の番号をtextに持つ番号付きリストの記号を作る。"""
    return f'<one:List><one:Number numberFormat="##." text="{text}"/></one:List>'


class OneNote2MarkdownTest(unittest.TestCase):
    """page_markdownの出力を検証する。"""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.image_dir = Path(self.temporary.name) / "images"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def convert(self, body: str) -> str:
        markdown, _ = onenote2markdown.page_markdown(page(body), self.image_dir, "01")
        return markdown

    def test_title_and_heading_styles_become_atx_headings(self) -> None:
        markdown = self.convert(
            oe("<span style='font-weight:bold'>概要</span>", 2)
            + oe("詳細", 4)
            + oe("本文")
        )
        self.assertEqual(markdown, "# 🚀 題名\n\n## 概要\n\n### 詳細\n\n本文\n")

    def test_bold_continues_around_inline_code(self) -> None:
        markdown = self.convert(
            oe(
                "<span style='font-weight:bold'>ツールを</span>"
                "<span style='font-weight:bold;font-family:\"Cascadia Code\"'>Links</span>"
                "<span style='font-weight:\nbold'>に追加</span>"
            )
        )
        self.assertIn("**ツールを`Links`に追加**\n", markdown)

    def test_lists_keep_numbers_nesting_and_list_boundaries(self) -> None:
        markdown = self.convert(
            oe(
                "手順",
                2,
                children=oe(
                    "一つ目", extra=number("1."), children=oe("子", extra=BULLET)
                )
                + oe("二つ目", extra=number("2."))
                + oe("箇条", extra=BULLET),
            )
        )
        self.assertIn("## 手順\n\n1. 一つ目\n   - 子\n2. 二つ目\n\n- 箇条\n", markdown)

    def test_task_items_nest_with_bullet_width(self) -> None:
        markdown = self.convert(
            oe("☒ 完了", extra=BULLET, children=oe("☐ 未完了", extra=BULLET))
        )
        self.assertIn("- [x] 完了\n  - [ ] 未完了\n", markdown)

    def test_code_box_becomes_fenced_code_without_escaping(self) -> None:
        markdown = self.convert(
            box(oe("$a = 1 * 2", 3) + oe("  Get-Date", 3), "#F2F2F2")
        )
        self.assertIn("```\n$a = 1 * 2\n  Get-Date\n```\n", markdown)

    def test_alert_box_drops_label_and_restores_alert(self) -> None:
        markdown = self.convert(
            box(
                oe("<span style='font-weight:bold;color:#9A6700'>Warning</span>")
                + oe("注意する"),
                "#FFF8C5",
            )
        )
        self.assertIn("> [!WARNING]\n> 注意する\n", markdown)

    def test_quote_box_becomes_block_quote(self) -> None:
        self.assertIn("> 引用\n", self.convert(box(oe("引用"), "#F6F8FA")))

    def test_table_escapes_pipes_and_unbolds_header(self) -> None:
        table = (
            "<one:OE><one:Table><one:Row>"
            '<one:Cell shadingColor="#DEEAF6"><one:OEChildren>'
            + oe("<span style='font-weight:bold'>列</span>")
            + "</one:OEChildren></one:Cell><one:Cell><one:OEChildren>"
            + oe("<span style='font-weight:bold'>値</span>")
            + "</one:OEChildren></one:Cell></one:Row><one:Row>"
            "<one:Cell><one:OEChildren>"
            + oe("a|b")
            + "</one:OEChildren></one:Cell><one:Cell><one:OEChildren>"
            + oe("<a href='https://example.com/'>リンク</a>")
            + "</one:OEChildren></one:Cell></one:Row></one:Table></one:OE>"
        )
        self.assertIn(
            "| 列 | 値 |\n| --- | --- |\n| a\\|b | [リンク](https://example.com/) |\n",
            self.convert(table),
        )

    def test_images_are_written_next_to_the_page(self) -> None:
        image = (
            f'<one:OE><one:Image format="png" alt="図"><one:Data>{PNG}</one:Data>'
            "</one:Image></one:OE>"
        )
        markdown, images = onenote2markdown.page_markdown(
            page(image), self.image_dir, "01"
        )
        self.assertIn("![図](images/01-01.png)\n", markdown)
        self.assertEqual(images, [self.image_dir / "01-01.png"])
        self.assertTrue(images[0].read_bytes().startswith(b"\x89PNG"))

    def test_markdown_syntax_in_text_is_escaped(self) -> None:
        markdown = self.convert(oe("# 見出しではない *星* &lt;tag&gt;"))
        self.assertIn("\\# 見出しではない \\*星\\* \\<tag\\>\n", markdown)

    def test_rule_line_becomes_thematic_break(self) -> None:
        self.assertIn("\n---\n", self.convert(oe("─" * 40)))


if __name__ == "__main__":
    unittest.main()
