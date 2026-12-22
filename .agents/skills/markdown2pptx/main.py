#!/usr/bin/env python3
"""PandocがPPTXの生成に使うスライドレイアウトが、テンプレートにそろっているかを検査する。"""

from __future__ import annotations

import argparse
import re
import sys
import time
import zipfile
from pathlib import Path

# Pandocがスライドの内容に応じて選ぶレイアウト名。名前で探すため、日本語版PowerPointで
# 作った「タイトル スライド」などのレイアウト名では見つからず、Pandoc既定のレイアウトになる。
REQUIRED_LAYOUTS = (
    "Title Slide",
    "Title and Content",
    "Section Header",
    "Two Content",
    "Comparison",
    "Content with Caption",
    "Blank",
)
LAYOUT_FILE = re.compile(r"^ppt/slideLayouts/slideLayout\d+\.xml$")
LAYOUT_NAME = re.compile(r'<p:cSld\b[^>]*\bname="([^"]*)"')


def layout_names(template: Path) -> list[str]:
    """テンプレートのスライドレイアウト名を、ファイルの順に返す。"""
    with zipfile.ZipFile(template) as archive:
        files = sorted(
            (name for name in archive.namelist() if LAYOUT_FILE.match(name)),
            key=lambda name: int(re.sub(r"\D", "", name.rsplit("/", 1)[1])),
        )
        names = []
        for name in files:
            match = LAYOUT_NAME.search(archive.read(name).decode("utf-8"))
            names.append(match.group(1) if match else "")
    return names


def main() -> int:
    """テンプレートのレイアウト名を表示し、足りないレイアウトがあれば1を返す。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path, help="検査するテンプレート（.pptx）")
    args = parser.parse_args()
    started = time.perf_counter()
    try:
        names = layout_names(args.template)
    except (OSError, zipfile.BadZipFile, UnicodeDecodeError) as error:
        print(f"cannot read template {args.template}: {error}", file=sys.stderr)
        return 2
    missing = [name for name in REQUIRED_LAYOUTS if name not in names]
    for name in names:
        print(f"layout name={name}")
    for name in missing:
        print(f"missing layout name={name}", file=sys.stderr)
    print(
        f"markdown2pptx template={args.template} layouts={len(names)} "
        f"missing={len(missing)} elapsed_seconds={time.perf_counter() - started:.3f}",
        file=sys.stderr,
    )
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
