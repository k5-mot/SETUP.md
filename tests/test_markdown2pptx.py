#!/usr/bin/env python3
"""markdown2pptxのテンプレートとPandocによるPPTX変換を回帰Testする。"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SKILL = REPOSITORY_ROOT / ".agents" / "skills" / "markdown2pptx"
TEMPLATE = SKILL / "references" / "template.pptx"
SAMPLE = SKILL / "tests" / "sample.md"
LAYOUT_NAME = re.compile(r'<p:cSld\b[^>]*\bname="([^"]*)"')


def slide_layouts(deck: Path) -> list[tuple[str, bool]]:
    """各スライドのレイアウト名と、発表者ノートの有無を順に返す。"""
    with zipfile.ZipFile(deck) as archive:
        names = archive.namelist()
        slides = sorted(
            (n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)),
            key=lambda n: int(re.sub(r"\D", "", n)),
        )
        result = []
        for slide in slides:
            rels = archive.read(
                slide.replace("slides/", "slides/_rels/") + ".rels"
            ).decode("utf-8")
            layout = re.search(r"slideLayouts/(slideLayout\d+\.xml)", rels)
            assert layout is not None
            xml = archive.read(f"ppt/slideLayouts/{layout.group(1)}").decode("utf-8")
            name = LAYOUT_NAME.search(xml)
            assert name is not None
            result.append((name.group(1), "notesSlide" in rels))
        return result


def check_template(template: Path) -> subprocess.CompletedProcess[str]:
    """テンプレートの検査を実行する。"""
    return subprocess.run(
        [sys.executable, str(SKILL / "main.py"), str(template)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class Markdown2PptxTest(unittest.TestCase):
    """既定テンプレートと変換結果を検証する。"""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_default_template_has_every_layout_pandoc_uses(self) -> None:
        result = check_template(TEMPLATE)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("missing=0", result.stderr)

    def test_default_template_uses_yu_gothic_for_japanese(self) -> None:
        with zipfile.ZipFile(TEMPLATE) as archive:
            theme = archive.read("ppt/theme/theme1.xml").decode("utf-8")

        self.assertEqual(theme.count('<a:ea typeface="Yu Gothic"/>'), 2)
        self.assertEqual(theme.count('<a:font script="Jpan" typeface="Yu Gothic"/>'), 2)

    def test_template_with_localized_layout_names_is_rejected(self) -> None:
        localized = self.root / "localized.pptx"
        with (
            zipfile.ZipFile(TEMPLATE) as source,
            zipfile.ZipFile(localized, "w") as target,
        ):
            for item in source.infolist():
                data = source.read(item.filename)
                if item.filename == "ppt/slideLayouts/slideLayout1.xml":
                    data = data.replace(
                        b'name="Title Slide"', 'name="タイトル スライド"'.encode()
                    )
                target.writestr(item, data)

        result = check_template(localized)

        self.assertEqual(result.returncode, 1)
        self.assertIn("missing layout name=Title Slide", result.stderr)

    def test_sample_deck_uses_the_template_layouts(self) -> None:
        deck = self.root / "sample.pptx"
        subprocess.run(
            [
                "pandoc",
                SAMPLE.name,
                "--to=pptx",
                "--slide-level=2",
                f"--reference-doc={TEMPLATE}",
                f"--output={deck}",
            ],
            cwd=SAMPLE.parent,
            check=True,
        )

        self.assertEqual(
            slide_layouts(deck),
            [
                ("Title Slide", False),
                ("Section Header", False),
                ("Title and Content", True),
                ("Title and Content", False),
                ("Section Header", False),
                ("Title and Content", False),
                ("Two Content", False),
                ("Title and Content", False),
                ("Title and Content", False),
            ],
        )
        with zipfile.ZipFile(deck) as archive:
            self.assertTrue(any(n.startswith("ppt/media/") for n in archive.namelist()))


if __name__ == "__main__":
    unittest.main()
