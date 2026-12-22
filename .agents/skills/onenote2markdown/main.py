#!/usr/bin/env python3
"""OneNoteのセクションファイル（.one）の各ページを、GitHub Flavored Markdownへ書き出す。"""

from __future__ import annotations

import argparse
import base64
import json
import logging
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

LOGGER = logging.getLogger(__name__)
EXPORT_SCRIPT = Path(__file__).with_name("export_onenote.ps1")
NS = {"one": "http://schemas.microsoft.com/office/onenote/2013/onenote"}
ONE = "{" + NS["one"] + "}"
# OneNoteの見出しスタイルh1〜h6を、ページタイトル（#）の1段下から割り当てる。
HEADING_LEVELS = {f"h{n}": min(n + 1, 6) for n in range(1, 7)}
CODE_FONTS = ("cascadia", "consolas", "courier", "biz udgothic", "ms gothic")
CODE_FILL = "#F2F2F2"
QUOTE_FILL = "#F6F8FA"
# markdown2onenoteがアラートの1セル表に塗る色と、先頭行の表示名。
ALERT_FILLS = {
    "#DDF4FF": ("NOTE", "Note"),
    "#DAFBE1": ("TIP", "Tip"),
    "#FBEFFF": ("IMPORTANT", "Important"),
    "#FFF8C5": ("WARNING", "Warning"),
    "#FFEBE9": ("CAUTION", "Caution"),
}
IMAGE_SUFFIXES = {"png": ".png", "jpg": ".jpg", "jpeg": ".jpg", "gif": ".gif"}
RULE = re.compile(r"^─{10,}$")
TASK = re.compile(r"^([☐☒])\s*")
LIST_MARKER = re.compile(r"^(- |\d+[.)] )")
# 行頭でMarkdownの記法と解釈される文字列。
BLOCK_START = re.compile(r"^(#{1,6}\s|>|[-+*]\s|\d+[.)]\s|={3,}|-{3,})")
UNSAFE_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


@dataclass
class Block:
    """Markdownの1ブロック。連続するリスト項目は空行を挟まずに並べる。"""

    lines: list[str]
    # リスト項目の種類（"-"、"."、")"）。種類が変わる位置では別のリストとして空行を挟む。
    list_kind: str | None = None


@dataclass
class Page:
    """1ページの変換状態。画像は書き出し先へ保存し、相対パスで参照する。"""

    styles: dict[str, str]
    image_dir: Path
    image_prefix: str
    images: list[Path] = field(default_factory=list)


class _InlineParser(HTMLParser):
    """OneNoteのT要素に入るHTML断片を、装飾付きの文字列の並びにする。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.runs: list[tuple[str, frozenset[str], str | None]] = []
        self.stack: list[tuple[str, frozenset[str], str | None]] = []

    def _current(self) -> tuple[frozenset[str], str | None]:
        if not self.stack:
            return frozenset(), None
        _, marks, href = self.stack[-1]
        return marks, href

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "br":
            self.runs.append(("\n", frozenset(), None))
            return
        marks, href = self._current()
        values = dict(attrs)
        marks = marks | _style_marks(values.get("style") or "")
        if tag == "a" and values.get("href"):
            href = values["href"]
        self.stack.append((tag, marks, href))

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                return

    def handle_data(self, data: str) -> None:
        marks, href = self._current()
        # OneNoteはHTML断片の属性の途中で改行するため、タグの外にある改行は空白として扱う。
        self.runs.append((data.replace("\r", "").replace("\n", " "), marks, href))


def _style_marks(style: str) -> frozenset[str]:
    # OneNoteは属性値の途中でも改行するため、空白と改行をすべて除いてから判定する。
    lowered = re.sub(r"\s+", "", style.lower())
    marks = set()
    if "font-weight:bold" in lowered:
        marks.add("bold")
    if "font-style:italic" in lowered:
        marks.add("italic")
    if "line-through" in lowered:
        marks.add("strike")
    if "text-decoration:underline" in lowered:
        marks.add("underline")
    if "vertical-align:super" in lowered:
        marks.add("sup")
    if "vertical-align:sub" in lowered:
        marks.add("sub")
    if "background:yellow" in lowered:
        marks.add("mark")
    family = re.search(r"font-family:([^;]+)", lowered)
    if (family and any(font in family.group(1) for font in CODE_FONTS)) or (
        CODE_FILL.lower() in lowered
    ):
        marks.add("code")
    return frozenset(marks)


def _escape(text: str, *, table: bool = False) -> str:
    text = re.sub(r"([\\`*\[\]<>])", r"\\\1", text).replace("~~", r"\~\~")
    return text.replace("|", r"\|") if table else text


# 外側から内側への入れ子の順。コードは記号を解釈しないため、常に最も内側に置く。
NESTING = ("bold", "italic", "strike", "underline", "mark", "sup", "sub")
MARKERS = {
    "bold": ("**", "**"),
    "italic": ("*", "*"),
    "strike": ("~~", "~~"),
    "underline": ("<ins>", "</ins>"),
    "mark": ("<mark>", "</mark>"),
    "sup": ("<sup>", "</sup>"),
    "sub": ("<sub>", "</sub>"),
}


def _core(text: str, marks: frozenset[str], *, table: bool) -> str:
    if "code" not in marks:
        return _escape(text, table=table)
    fence = "``" if "`" in text else "`"
    code = text.replace("|", r"\|") if table else text
    return f"{fence}{code}{fence}"


def _render_runs(
    runs: list[tuple[str, frozenset[str], str | None]], *, table: bool
) -> str:
    """装飾が変わる位置でだけ記号を開閉し、太字の中のコードなどを分断しない。"""
    out: list[str] = []
    opened: list[str] = []
    # 装飾の内側に空白があると強調として解釈されないため、末尾の空白は閉じた後に出す。
    pending = ""

    def close(keep: list[str]) -> None:
        nonlocal pending
        while opened and opened != keep[: len(opened)]:
            out.append(MARKERS[opened.pop()][1])
        out.append(pending)
        pending = ""

    for text, marks, href in runs:
        if text == "\n":
            close([])
            out.append("<br>")
            continue
        core = text.strip(" ")
        if not core:
            pending += text
            continue
        lead = text[: len(text) - len(text.lstrip(" "))]
        want = [mark for mark in NESTING if mark in marks]
        if href:
            # リンクは1つの範囲として閉じ、内側の装飾もリンクの中で完結させる。
            close([])
            inner = (
                "".join(MARKERS[m][0] for m in want)
                + _core(core, marks, table=table)
                + "".join(MARKERS[m][1] for m in reversed(want))
            )
            out.append(f"{lead}[{inner}]({href.replace(' ', '%20')})")
            pending = text[len(text.rstrip(" ")) :]
            continue
        close(want)
        out.append(lead)
        for mark in want[len(opened) :]:
            out.append(MARKERS[mark][0])
            opened.append(mark)
        out.append(_core(core, marks, table=table))
        pending = text[len(text.rstrip(" ")) :]
    close([])
    return "".join(out)


def inline(
    fragment: str,
    *,
    plain: bool = False,
    drop: frozenset[str] = frozenset(),
    table: bool = False,
) -> str:
    """T要素のHTML断片をMarkdownの行内表記にする。plainなら装飾を付けない。"""
    parser = _InlineParser()
    parser.feed(fragment)
    parser.close()
    if plain:
        return "".join(text for text, _, _ in parser.runs)
    merged: list[tuple[str, frozenset[str], str | None]] = []
    for text, marks, href in parser.runs:
        marks = marks - drop
        if (
            merged
            and merged[-1][1:] == (marks, href)
            and "\n" not in (text, merged[-1][0])
        ):
            merged[-1] = (merged[-1][0] + text, marks, href)
        else:
            merged.append((text, marks, href))
    return _render_runs(merged, table=table)


def _text_fragment(oe: ET.Element) -> str | None:
    t = oe.find("one:T", NS)
    return None if t is None else t.text or ""


def _style_name(oe: ET.Element, page: Page) -> str:
    return page.styles.get(oe.get("quickStyleIndex", ""), "")


def _safe_line(text: str) -> str:
    return "\\" + text if BLOCK_START.match(text) else text


def _cell_text(cell: ET.Element, page: Page) -> str:
    parts = []
    for oe in cell.iterfind(".//one:OE", NS):
        fragment = _text_fragment(oe)
        if fragment is not None:
            parts.append(inline(fragment, table=True).strip())
        image = oe.find("one:Image", NS)
        if image is not None:
            parts.append(_image(image, page))
    return "<br>".join(part for part in parts if part)


def _image(image: ET.Element, page: Page) -> str:
    alt = _escape(image.get("alt", "").strip())
    data = image.find("one:Data", NS)
    if data is None or not data.text:
        return f"［{alt or '画像'}］"
    suffix = IMAGE_SUFFIXES.get(image.get("format", "png").lower(), ".png")
    path = page.image_dir / f"{page.image_prefix}-{len(page.images) + 1:02d}{suffix}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(base64.b64decode(data.text))
    page.images.append(path)
    return f"![{alt}]({page.image_dir.name}/{path.name})"


def _one_cell_box(cell: ET.Element, page: Page) -> Block:
    fill = (cell.get("shadingColor") or "").upper()
    oes = cell.findall("one:OEChildren/one:OE", NS)
    is_code = fill == CODE_FILL or (
        oes and all(_style_name(oe, page) == "code" for oe in oes)
    )
    if is_code:
        lines = [inline(_text_fragment(oe) or "", plain=True) for oe in oes]
        fence = "````" if any(line.startswith("```") for line in lines) else "```"
        return Block([fence, *lines, fence])
    prefix: list[str] = []
    if fill in ALERT_FILLS:
        kind, label = ALERT_FILLS[fill]
        first = _text_fragment(oes[0]) if oes else None
        # 先頭の表示名はアラートの種類から決まるため、本文には含めない。
        if first is not None and inline(first, plain=True).strip() == label:
            oes = oes[1:]
        prefix = [f"[!{kind}]"]
    body = _join(_blocks(oes, page))
    lines = [*prefix, *body] if prefix else body
    return Block([f"> {line}".rstrip() for line in lines])


def _table(table: ET.Element, page: Page) -> Block:
    rows = table.findall("one:Row", NS)
    cells = [row.findall("one:Cell", NS) for row in rows]
    if len(rows) == 1 and len(cells[0]) == 1:
        return _one_cell_box(cells[0][0], page)
    width = max(len(row) for row in cells)
    text = [[_cell_text(cell, page) for cell in row] for row in cells]
    text = [row + [""] * (width - len(row)) for row in text]
    aligns = []
    for column in range(width):
        oe = cells[0][column].find(".//one:OE", NS) if column < len(cells[0]) else None
        align = oe.get("alignment") if oe is not None else None
        aligns.append({"center": ":---:", "right": "---:"}.get(align or "", "---"))
    # 見出し行の太字はGFMの見出し行が表すため、外す。
    header = [re.sub(r"^\*\*(.*)\*\*$", r"\1", cell) for cell in text[0]]
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(aligns) + " |",
        *("| " + " | ".join(row) + " |" for row in text[1:]),
    ]
    return Block(lines)


def _list_marker(oe: ET.Element) -> str | None:
    list_element = oe.find("one:List", NS)
    if list_element is not None:
        number = list_element.find("one:Number", NS)
        if number is not None:
            # textはOneNoteが表示している番号（例: 2.）で、開始番号の指定と連番を反映している。
            shown = re.match(r"^\d+[.)]", number.get("text", ""))
            if shown:
                return shown.group(0) + " "
            return "1) " if ")" in number.get("numberFormat", "") else "1. "
        return "- "
    tag = oe.find("one:Tag", NS)
    if tag is not None:
        return "- [x] " if tag.get("completed") == "true" else "- [ ] "
    return None


def _oe_block(oe: ET.Element, page: Page) -> Block | None:
    table = oe.find("one:Table", NS)
    if table is not None:
        return _table(table, page)
    image = oe.find("one:Image", NS)
    if image is not None:
        return Block([_image(image, page)])
    for name in ("InsertedFile", "MediaFile"):
        attached = oe.find(f"one:{name}", NS)
        if attached is not None:
            return Block(
                [f"［添付ファイル: {_escape(attached.get('preferredName', ''))}］"]
            )
    fragment = _text_fragment(oe)
    if fragment is None:
        return None
    style = _style_name(oe, page)
    if style in HEADING_LEVELS:
        # 見出しの太字はmarkdown2onenoteが付けた装飾であり、見出しの記法が表すため外す。
        text = inline(fragment, drop=frozenset({"bold"})).strip()
        return Block([f"{'#' * HEADING_LEVELS[style]} {text}"]) if text else None
    if style == "code":
        return Block(["```", inline(fragment, plain=True), "```"])
    text = inline(fragment).strip()
    if RULE.match(inline(fragment, plain=True).strip()):
        return Block(["---"])
    marker = _list_marker(oe)
    if marker is None:
        return Block([_safe_line(text)]) if text else None
    task = TASK.match(text)
    if marker == "- " and task:
        marker = "- [x] " if task.group(1) == "☒" else "- [ ] "
        text = text[task.end() :]
    kind = "-" if marker.startswith("-") else marker.strip()[-1]
    return Block([marker + text], list_kind=kind)


def _blocks(oes: list[ET.Element], page: Page) -> list[Block]:
    blocks: list[Block] = []
    for oe in oes:
        block = _oe_block(oe, page)
        children = _blocks(oe.findall("one:OEChildren/one:OE", NS), page)
        if block is not None and block.list_kind:
            # リスト項目の子は項目の本文として、記号の幅だけ字下げする。
            marker = LIST_MARKER.match(block.lines[0])
            indent = " " * (len(marker.group(1)) if marker else 2)
            nested = _join(children)
            if children and not children[0].list_kind:
                nested = ["", *nested]
            block.lines += [f"{indent}{line}".rstrip() for line in nested]
            blocks.append(block)
            continue
        if block is not None:
            blocks.append(block)
        # 見出しや段落の子（markdown2onenoteはリストを見出しの子にする）は、同じ深さに並べる。
        blocks += children
    return _merge_code(blocks)


def _merge_code(blocks: list[Block]) -> list[Block]:
    # 1行ずつのコード段落が続く場合は、1つのコードブロックにまとめる。
    merged: list[Block] = []
    for block in blocks:
        if (
            merged
            and block.lines[0] == "```"
            and len(block.lines) == 3
            and merged[-1].lines[0] == "```"
        ):
            merged[-1].lines[-1:] = [block.lines[1], "```"]
        else:
            merged.append(block)
    return merged


def _join(blocks: list[Block]) -> list[str]:
    lines: list[str] = []
    previous: Block | None = None
    for block in blocks:
        if previous is not None and (
            previous.list_kind is None or previous.list_kind != block.list_kind
        ):
            lines.append("")
        lines += block.lines
        previous = block
    return lines


def page_markdown(
    xml: str, image_dir: Path, image_prefix: str
) -> tuple[str, list[Path]]:
    """ページXMLをMarkdownにする。画像はimage_dirへ書き出し、書き出したパスも返す。"""
    root = ET.fromstring(xml)
    styles = {
        style.get("index", ""): style.get("name", "")
        for style in root.iterfind("one:QuickStyleDef", NS)
    }
    page = Page(styles, image_dir, image_prefix)
    title_fragment = root.find("one:Title/one:OE/one:T", NS)
    title = (
        inline(title_fragment.text or "", plain=True).strip()
        if title_fragment is not None
        else ""
    )
    blocks = [Block([f"# {_escape(title or root.get('name', ''))}"])]
    for outline in root.iterfind("one:Outline", NS):
        blocks += _blocks(outline.findall("one:OEChildren/one:OE", NS), page)
    return "\n".join(_join(blocks)) + "\n", page.images


def _file_name(title: str) -> str:
    return UNSAFE_NAME.sub("_", title).strip(" .") or "page"


def parse_args() -> argparse.Namespace:
    """コマンドライン引数を解釈する。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sections", nargs="+", type=Path, help="変換する.oneファイル")
    parser.add_argument(
        "--output-dir", "-o", type=Path, required=True, help="書き出すディレクトリ"
    )
    args = parser.parse_args()
    invalid = [
        str(path)
        for path in args.sections
        if not path.is_file() or path.suffix.lower() != ".one"
    ]
    if invalid:
        parser.error(f"not a .one file: {', '.join(invalid)}")
    stems = [path.stem for path in args.sections]
    duplicates = sorted({stem for stem in stems if stems.count(stem) > 1})
    if duplicates:
        parser.error(f"sections share a name: {', '.join(duplicates)}")
    return args


def main() -> int:
    """各セクションのページを、セクション名のディレクトリへ1ページ1ファイルで書き出す。"""
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as temp:
        notebook = Path(temp) / "notebook"
        pages = Path(temp) / "pages"
        notebook.mkdir()
        pages.mkdir()
        # OneNoteで開くとセクションファイルが更新されるため、入力のコピーを開く。
        # ファイル名の連番でOneNote側の読み込み順を入力順にそろえる。
        for number, section in enumerate(args.sections, 1):
            shutil.copy2(section, notebook / f"{number:03d}-{section.name}")
        # PowerShell 7からはOneNoteのCOMを呼べない環境があるため、Windows PowerShell 5.1で実行する。
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(EXPORT_SCRIPT),
                "-NotebookDir",
                str(notebook),
                "-PageDir",
                str(pages),
            ],
            check=True,
        )
        manifest = json.loads((pages / "manifest.json").read_text(encoding="utf-8-sig"))
        counts: dict[str, int] = {}
        for entry in manifest:
            section = entry["section"].split("-", 1)[1]
            counts[section] = counts.get(section, 0) + 1
            number = counts[section]
            directory = args.output_dir / section
            directory.mkdir(parents=True, exist_ok=True)
            name = f"{number:02d}-{_file_name(entry['title'])}"
            markdown, images = page_markdown(
                Path(entry["file"]).read_text(encoding="utf-8"),
                directory / "images",
                f"{number:02d}",
            )
            output = directory / f"{name}.md"
            output.write_text(markdown, encoding="utf-8", newline="\n")
            LOGGER.info("page output=%s images=%d", output, len(images))
    LOGGER.info(
        "onenote2markdown sections=%d pages=%d output_dir=%s elapsed_seconds=%.3f",
        len(args.sections),
        len(manifest),
        args.output_dir,
        time.perf_counter() - started,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
