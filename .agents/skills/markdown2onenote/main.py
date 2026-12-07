#!/usr/bin/env python3
"""GitHub Flavored MarkdownをOneNoteのページに変換し、セクションファイルへ書き出す。"""

from __future__ import annotations

import argparse
import html
import json
import logging
import re
import subprocess
import tempfile
import time
from pathlib import Path

LOGGER = logging.getLogger(__name__)
PUBLISH_SCRIPT = Path(__file__).with_name("publish_onenote.ps1")
NS = "http://schemas.microsoft.com/office/onenote/2013/onenote"
BASE_FONT = "Yu Gothic"
CODE_FONT = "Cascadia Code"
# Cascadia Codeは日本語の字形を持たず、OneNoteがMS明朝で代替表示するため、日本語には等幅のBIZ UDゴシックを指定する。
CODE_JA_FONT = "BIZ UDGothic"

# OneNote標準の見出しスタイル名（h1、h2）を使い、ナビゲーションで見出しとして扱わせる。
STYLE_DEFS = f"""
<one:QuickStyleDef index="0" name="PageTitle" fontColor="automatic" highlightColor="automatic" font="{BASE_FONT}" fontSize="20.0" spaceBefore="0.0" spaceAfter="0.0" />
<one:QuickStyleDef index="1" name="p" fontColor="automatic" highlightColor="automatic" font="{BASE_FONT}" fontSize="11.0" spaceBefore="0.0" spaceAfter="0.0" />
<one:QuickStyleDef index="2" name="h1" fontColor="#1E4E79" highlightColor="automatic" font="{BASE_FONT}" fontSize="16.0" bold="true" spaceBefore="0.8" spaceAfter="0.3" />
<one:QuickStyleDef index="3" name="h2" fontColor="#2E75B5" highlightColor="automatic" font="{BASE_FONT}" fontSize="13.0" bold="true" spaceBefore="0.6" spaceAfter="0.2" />
<one:QuickStyleDef index="4" name="code" fontColor="automatic" highlightColor="automatic" font="{CODE_FONT}" fontSize="10.0" spaceBefore="0.0" spaceAfter="0.0" />
"""
STYLE_P, STYLE_H1, STYLE_H2, STYLE_CODE = 1, 2, 3, 4
# GitHubのアラートの種類ごとの [表示名, 表示名の色, 背景色]。色はGitHubの表示に合わせ、絵文字はOneNoteやPDFで文字化けするため使わない。
ALERTS = {
    "NOTE": ("Note", "#0969DA", "#DDF4FF"),
    "TIP": ("Tip", "#1A7F37", "#DAFBE1"),
    "IMPORTANT": ("Important", "#8250DF", "#FBEFFF"),
    "WARNING": ("Warning", "#9A6700", "#FFF8C5"),
    "CAUTION": ("Caution", "#CF222E", "#FFEBE9"),
}


def _jp(escaped: str) -> str:
    return re.sub(
        r"([^\x00-\x7F]+)",
        f"<span style='font-family:\"{CODE_JA_FONT}\"'>\\1</span>",
        escaped,
    )


def _inline(text: str) -> str:
    tokens: list[str] = []

    def keep(fragment: str) -> str:
        tokens.append(fragment)
        return f"\x00{len(tokens) - 1}\x00"

    def code(match: re.Match[str]) -> str:
        escaped = _jp(html.escape(match.group(1), quote=False))
        return keep(
            f"<span style='font-family:{CODE_FONT};background:#F2F2F2'>{escaped}</span>"
        )

    def link(match: re.Match[str]) -> str:
        label, url = match.group(1), match.group(2)
        # 文書内や他の手順書へのリンクはOneNoteでは辿れないため、文字列だけを残す。
        if not url.startswith(("http://", "https://")):
            return label
        return keep(f'<a href="{html.escape(url)}">') + label + keep("</a>")

    text = re.sub(r"`([^`]+)`", code, text)
    text = re.sub(r"\[((?:[^\[\]]|\x00\d+\x00)+)\]\(([^)\s]+)\)", link, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<span style='font-weight:bold'>\1</span>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: tokens[int(m.group(1))], text)


def _cdata(fragment: str) -> str:
    return "<![CDATA[" + fragment.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def _oe(
    fragment: str, style: int = STYLE_P, children: str = "", bullet: bool = False
) -> str:
    bullet_xml = '<one:List><one:Bullet bullet="2" /></one:List>' if bullet else ""
    child_xml = f"<one:OEChildren>{children}</one:OEChildren>" if children else ""
    return (
        f'<one:OE quickStyleIndex="{style}">{bullet_xml}'
        f"<one:T>{_cdata(fragment)}</one:T>{child_xml}</one:OE>"
    )


def _table(
    rows: list[list[list[str]]],
    widths: list[float],
    header: bool,
    shading: str | None = None,
    style: int = STYLE_P,
) -> str:
    columns = "".join(
        f'<one:Column index="{i}" width="{w}" isLocked="true" />'
        for i, w in enumerate(widths)
    )
    xml_rows = []
    for r, row in enumerate(rows):
        is_header = header and r == 0
        shade = shading or ("#DEEAF6" if is_header else None)
        shade_attr = f' shadingColor="{shade}"' if shade else ""
        cells = []
        for lines in row:
            content = "".join(
                _oe(
                    f"<span style='font-weight:bold'>{line}</span>"
                    if is_header
                    else line,
                    style,
                )
                for line in lines
            )
            cells.append(
                f"<one:Cell{shade_attr}><one:OEChildren>{content}"
                "</one:OEChildren></one:Cell>"
            )
        xml_rows.append("<one:Row>" + "".join(cells) + "</one:Row>")
    return (
        '<one:OE><one:Table bordersVisible="true">'
        f"<one:Columns>{columns}</one:Columns>{''.join(xml_rows)}</one:Table></one:OE>"
    )


def _code_block(lines: list[str]) -> str:
    rendered = []
    for line in lines or [""]:
        escaped = html.escape(line, quote=False)
        stripped = escaped.lstrip(" ")
        # OneNoteは先頭の空白を詰めるため、インデントを&nbsp;で保持する。
        indent = "&nbsp;" * (len(escaped) - len(stripped))
        rendered.append(indent + _jp(stripped))
    return _table(
        [[rendered]], [560.0], header=False, shading="#F2F2F2", style=STYLE_CODE
    )


def _mermaid_flow(lines: list[str]) -> str:
    # OneNoteはMermaidを描画できないため、ノードを出現順の番号付きリストにする。
    labels: dict[str, str] = {}
    groups: dict[str, str] = {}
    order: list[str] = []
    current_group = None
    for line in lines:
        subgraph = re.match(r'\s*subgraph\s+\w+\["(.+)"\]', line)
        if subgraph:
            current_group = subgraph.group(1)
            continue
        if line.strip() == "end":
            current_group = None
            continue
        for node_id, label in re.findall(r'(\w+)\["([^"]+)"\]', line):
            labels[node_id] = label.replace("<br/>", " ")
            if node_id not in order:
                order.append(node_id)
            if current_group:
                groups[node_id] = current_group
    items = "".join(
        _oe(
            f"{n}. "
            + (f"［{groups[node_id]}］" if node_id in groups else "")
            + html.escape(labels[node_id], quote=False)
        )
        for n, node_id in enumerate(order, 1)
    )
    return _oe("作業の流れ", children=items)


def _alert(kind: str, lines: list[str]) -> str:
    # GitHubのアラート（> [!TIP] など）を、種類ごとの色で塗った1セルの表にする。
    label, color, shading = ALERTS[kind]
    title = _oe(f"<span style='font-weight:bold;color:{color}'>{label}</span>")
    return (
        '<one:OE><one:Table bordersVisible="true">'
        '<one:Columns><one:Column index="0" width="600.0" isLocked="true" /></one:Columns>'
        f'<one:Row><one:Cell shadingColor="{shading}"><one:OEChildren>'
        f"{title}{_convert_body(lines)}"
        "</one:OEChildren></one:Cell></one:Row></one:Table></one:OE>"
    )


def _markdown_table(lines: list[str]) -> str:
    rows = []
    for line in lines:
        cells = [cell.strip() for cell in line.strip().split("|")[1:-1]]
        if not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
            rows.append([[_inline(cell)] for cell in cells])
    weights = [max(len(row[k][0]) for row in rows) for k in range(len(rows[0]))]
    total = sum(weights) or 1
    widths = [max(80.0, round(620.0 * w / total, 1)) for w in weights]
    return _table(rows, widths, header=True)


def _list_level(indent: int) -> int:
    if indent < 2:
        return 0
    return 1 if indent < 5 else 2


def _convert_body(lines: list[str]) -> str:
    # 見出しと段落は子要素を持てるよう [本文, スタイル, 子要素] で、表やコードはXMLで持つ。
    out: list[tuple[str, int, list[str]] | str] = []
    # 入れ子のリストを [階層, 本文, 子要素, 箇条書きか] の形で積む。
    stack: list[tuple[int, list[str], list[str], bool]] = []

    def pop_list() -> None:
        _, text, children, bullet = stack.pop()
        xml = _oe(text[0], children="".join(children), bullet=bullet)
        if stack:
            stack[-1][2].append(xml)
        elif out and isinstance(out[-1], tuple):
            # OneNoteは行頭記号を本文の開始位置より左に置くため、直前の見出しや段落の子要素にして開始位置をそろえる。
            out[-1][2].append(xml)
        else:
            out.append(xml)

    def flush_list() -> None:
        while stack:
            pop_list()

    def close_deeper(indent: int) -> bool:
        # 字下げしたブロックを入れる箇条書きだけを残し、それより深い箇条書きを閉じる。
        level = _list_level(indent)
        while stack and stack[-1][0] >= level:
            pop_list()
        return bool(stack)

    i = 0
    previous_blank = False
    while i < len(lines):
        line = lines[i]
        fence = re.match(r"^(\s*)```(.*)$", line)
        if fence:
            indent = len(fence.group(1))
            end = i + 1
            while not lines[end].lstrip().startswith("```"):
                end += 1
            # 箇条書きの中のコードブロックは、箇条書きの字下げを除いてから変換する。
            body = [
                text[indent:] if not text[:indent].strip() else text.lstrip()
                for text in lines[i + 1 : end]
            ]
            is_mermaid = fence.group(2).strip() == "mermaid"
            xml = _mermaid_flow(body) if is_mermaid else _code_block(body)
            if indent and close_deeper(indent):
                stack[-1][2].append(xml)
            else:
                flush_list()
                out.append(xml)
            i = end + 1
            previous_blank = False
            continue
        if not line.strip():
            # 空行で箇条書きを閉じず、後続の行が字下げされているかで判断する。
            previous_blank = True
            i += 1
            continue
        # 空行の後の字下げした段落は、箇条書きの子要素の段落にする。
        if (
            stack
            and line.startswith("   ")
            and previous_blank
            and close_deeper(len(line) - len(line.lstrip()))
        ):
            stack[-1][2].append(_oe(_inline(line.strip())))
            i += 1
            previous_blank = False
            continue
        previous_blank = False
        alert = re.match(r"^> \[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$", line)
        if alert:
            flush_list()
            end = i + 1
            while end < len(lines) and lines[end].startswith(">"):
                end += 1
            body = [re.sub(r"^> ?", "", text) for text in lines[i + 1 : end]]
            out.append(_alert(alert.group(1), body))
            i = end
            continue
        if line.startswith("|"):
            flush_list()
            end = i
            while end < len(lines) and lines[end].startswith("|"):
                end += 1
            out.append(_markdown_table(lines[i:end]))
            i = end
            continue
        heading = re.match(r"^(#{2,3})\s+(.*)$", line)
        if heading:
            flush_list()
            style = STYLE_H1 if heading.group(1) == "##" else STYLE_H2
            out.append((_inline(heading.group(2)), style, []))
            i += 1
            continue
        item = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if item:
            level = _list_level(len(item.group(1)))
            while stack and stack[-1][0] >= level:
                pop_list()
            marker = item.group(2)
            numbered = marker[0].isdigit()
            text = (f"{marker} " if numbered else "") + _inline(item.group(3))
            stack.append((level, [text], [], not numbered))
            i += 1
            continue
        if stack and line.startswith("   ") and line.strip():
            stack[-1][1][0] += " " + _inline(line.strip())
            i += 1
            continue
        flush_list()
        if line.strip() and not line.startswith("<!--"):
            text = line.lstrip("> ") if line.startswith(">") else line
            out.append((_inline(text), STYLE_P, []))
        i += 1
    flush_list()
    return "".join(
        item if isinstance(item, str) else _oe(item[0], item[1], "".join(item[2]))
        for item in out
    )


def _sections(markdown: str) -> tuple[str, list[str]]:
    """H1をページタイトルにし、目次を除いた本文の行を返す。"""
    title = ""
    body: list[str] = []
    in_fence = False
    skipping = False
    for line in markdown.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith("# "):
            title = line[2:].strip()
            continue
        if not in_fence and line.startswith("## "):
            # 目次のリンクはOneNoteでは辿れないため、ページのナビゲーションに任せる。
            skipping = "目次" in line
        if not skipping:
            body.append(line)
    return title, body


def page_xml(markdown: str) -> tuple[str, str]:
    """MarkdownからOneNoteのページタイトルとページXMLを作る。"""
    title, body = _sections(markdown)
    xml = (
        f'<one:Page xmlns:one="{NS}" ID="__PAGE_ID__">{STYLE_DEFS}'
        f'<one:Title><one:OE quickStyleIndex="0"><one:T>'
        f"{_cdata(html.escape(title, quote=False))}</one:T></one:OE></one:Title>"
        f"<one:Outline><one:OEChildren>{_convert_body(body)}</one:OEChildren>"
        "</one:Outline></one:Page>"
    )
    return title, xml


def main() -> int:
    """Markdownを1ファイル1ページとしてOneNoteへ登録し、セクションファイルを書き出す。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", nargs="+", type=Path, help="1ページにするMarkdown")
    parser.add_argument("--notebook", required=True, help="登録先のノートブック名")
    parser.add_argument(
        "--section", help="登録先のセクション名（既定は出力のファイル名）"
    )
    parser.add_argument(
        "--output", required=True, type=Path, help="書き出す.oneファイル"
    )
    args = parser.parse_args()
    section = args.section or args.output.stem
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as temp:
        manifest = []
        for n, path in enumerate(args.markdown, 1):
            title, xml = page_xml(path.read_text(encoding="utf-8"))
            page_file = Path(temp) / f"{n:02d}.xml"
            page_file.write_text(xml, encoding="utf-8")
            manifest.append({"title": title, "file": str(page_file)})
        (Path(temp) / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8"
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        # PowerShell 7からはOneNoteのCOMを呼べない環境があるため、Windows PowerShell 5.1で実行する。
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(PUBLISH_SCRIPT),
                "-PageDir",
                temp,
                "-NotebookName",
                args.notebook,
                "-SectionName",
                section,
                "-OutputFile",
                str(args.output.resolve()),
            ],
            check=True,
        )
    LOGGER.info(
        "onenote pages=%d output=%s elapsed_seconds=%.3f",
        len(manifest),
        args.output,
        time.perf_counter() - started,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
