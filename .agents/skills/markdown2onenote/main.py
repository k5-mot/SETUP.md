#!/usr/bin/env python3
"""GitHub Flavored MarkdownをOneNoteのページに変換し、セクションファイルへ書き出す。"""

from __future__ import annotations

import argparse
import base64
import html
import json
import logging
import re
import struct
import subprocess
import tempfile
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import unquote

LOGGER = logging.getLogger(__name__)
PUBLISH_SCRIPT = Path(__file__).with_name("publish_onenote.ps1")
NS = "http://schemas.microsoft.com/office/onenote/2013/onenote"
BASE_FONT = "Yu Gothic"
CODE_FONT = "Cascadia Code"
# Cascadia Codeは日本語の字形を持たず、OneNoteがMS明朝で代替表示するため、日本語には等幅のBIZ UDゴシックを指定する。
CODE_JA_FONT = "BIZ UDGothic"
# Yu Gothicは絵文字の字形を持たず、PDFで□になるため、絵文字には絵文字用のフォントを指定する。
EMOJI_FONT = "Segoe UI Emoji"
EMOJI = re.compile(
    r"[\U0001F000-\U0001FAFF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]+"
)

# OneNote標準の見出しスタイル名（h1〜h5）を使い、ナビゲーションで見出しとして扱わせる。
# 見出しの太字はスタイルでなく文字に付ける。スタイルの太字は絵文字にも掛かり、PDFで□になるため。
STYLE_DEFS = f"""
<one:QuickStyleDef index="0" name="PageTitle" fontColor="automatic" highlightColor="automatic" font="{BASE_FONT}" fontSize="20.0" spaceBefore="0.0" spaceAfter="0.0" />
<one:QuickStyleDef index="1" name="p" fontColor="automatic" highlightColor="automatic" font="{BASE_FONT}" fontSize="11.0" spaceBefore="0.0" spaceAfter="0.0" />
<one:QuickStyleDef index="2" name="h1" fontColor="#1E4E79" highlightColor="automatic" font="{BASE_FONT}" fontSize="16.0" spaceBefore="0.8" spaceAfter="0.3" />
<one:QuickStyleDef index="3" name="h2" fontColor="#2E75B5" highlightColor="automatic" font="{BASE_FONT}" fontSize="13.0" spaceBefore="0.6" spaceAfter="0.2" />
<one:QuickStyleDef index="4" name="code" fontColor="automatic" highlightColor="automatic" font="{CODE_FONT}" fontSize="10.0" spaceBefore="0.0" spaceAfter="0.0" />
<one:QuickStyleDef index="5" name="h3" fontColor="#1E4E79" highlightColor="automatic" font="{BASE_FONT}" fontSize="12.0" spaceBefore="0.4" spaceAfter="0.1" />
<one:QuickStyleDef index="6" name="h4" fontColor="#2E75B5" highlightColor="automatic" font="{BASE_FONT}" fontSize="11.0" spaceBefore="0.3" spaceAfter="0.1" />
<one:QuickStyleDef index="7" name="h5" fontColor="#595959" highlightColor="automatic" font="{BASE_FONT}" fontSize="11.0" italic="true" spaceBefore="0.3" spaceAfter="0.1" />
"""
STYLE_P, STYLE_H1, STYLE_H2, STYLE_CODE, STYLE_H3, STYLE_H4, STYLE_H5 = range(1, 8)
# ページタイトル以外のレベル1見出しは、レベル2見出しと同じ大きさで表示する。
HEADING_STYLES = {
    1: STYLE_H1,
    2: STYLE_H1,
    3: STYLE_H2,
    4: STYLE_H3,
    5: STYLE_H4,
    6: STYLE_H5,
}
# GitHubのアラートの種類ごとの [表示名, 表示名の色, 背景色]。色はGitHubの表示に合わせ、絵文字はOneNoteやPDFで文字化けするため使わない。
ALERTS = {
    "note": ("Note", "#0969DA", "#DDF4FF"),
    "tip": ("Tip", "#1A7F37", "#DAFBE1"),
    "important": ("Important", "#8250DF", "#FBEFFF"),
    "warning": ("Warning", "#9A6700", "#FFF8C5"),
    "caution": ("Caution", "#CF222E", "#FFEBE9"),
}
BOLD = "<span style='font-weight:bold'>"
CODE_STYLE = f"font-family:{CODE_FONT};background:#F2F2F2"
INLINE_STYLES = {
    "Emph": "font-style:italic",
    "Strong": "font-weight:bold",
    "Strikeout": "text-decoration:line-through",
    "Underline": "text-decoration:underline",
    "Superscript": "vertical-align:super",
    "Subscript": "vertical-align:sub",
}
HTML_STYLES = {
    "b": "font-weight:bold",
    "strong": "font-weight:bold",
    "i": "font-style:italic",
    "em": "font-style:italic",
    "s": "text-decoration:line-through",
    "del": "text-decoration:line-through",
    "strike": "text-decoration:line-through",
    "u": "text-decoration:underline",
    "ins": "text-decoration:underline",
    "sup": "vertical-align:super",
    "sub": "vertical-align:sub",
    "mark": "background:yellow",
    "kbd": CODE_STYLE,
    "code": CODE_STYLE,
}
# GFMのtagfilterと同じく、これらのタグは無効化して文字のまま表示する。
TAGFILTER = {
    "title",
    "textarea",
    "style",
    "xmp",
    "iframe",
    "noembed",
    "noframes",
    "script",
    "plaintext",
}
ALIGNMENTS = {"AlignCenter": "center", "AlignRight": "right"}
LINK_SCHEMES = ("http://", "https://", "mailto:")
IMAGE_FORMATS = {".png": "png", ".jpg": "jpg", ".jpeg": "jpg", ".gif": "gif"}
MAX_IMAGE_WIDTH = 560.0
# 行内要素の変換結果に埋め込み、段落を複数のOEへ分ける位置を示す。
LINE_BREAK = "\x01"
IMAGE_MARK = "\x02"
RULE = "<span style='color:#8C959F'>" + "─" * 40 + "</span>"

# 見出しと段落は子要素を後から追加できるよう辞書で、表やコードはXMLの文字列で持つ。
Node = dict[str, Any] | str


@dataclass
class _Page:
    base_dir: Path
    notes: list[list[dict[str, Any]]] = field(default_factory=list)


def _jp(escaped: str) -> str:
    return re.sub(
        r"([^\x00-\x7F]+)",
        f"<span style='font-family:\"{CODE_JA_FONT}\"'>\\1</span>",
        escaped,
    )


def _cdata(fragment: str) -> str:
    return "<![CDATA[" + fragment.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def _text(raw: str) -> str:
    # 和文どうしの改行は空白を入れずにつなぎ、それ以外の改行は空白にする。
    raw = re.sub(r"(?<=[^\x00-\x7F])\n(?=[^\x00-\x7F])", "", raw).replace("\n", " ")
    escaped = html.escape(raw, quote=False)
    # PandocはGitHubが対応するチルダ1つの取消線を解釈しないため、ここで変換する。
    escaped = re.sub(
        r"(?<!~)~([^\s~](?:[^~]*[^\s~])?)~(?!~)",
        r"<span style='text-decoration:line-through'>\1</span>",
        escaped,
    )
    # 太字のSegoe UI EmojiはPDFで□になるため、見出しの中でも標準の太さにする。
    return EMOJI.sub(
        lambda m: (
            f"<span style='font-family:\"{EMOJI_FONT}\";font-weight:normal'>"
            f"{m.group()}</span>"
        ),
        escaped,
    )


def _code_span(code: str) -> str:
    return f"<span style='{CODE_STYLE}'>{_jp(html.escape(code, quote=False))}</span>"


def _strings(node: Any) -> Iterator[str]:
    if isinstance(node, list):
        for child in node:
            yield from _strings(child)
    elif isinstance(node, dict):
        kind = node.get("t")
        if kind == "Str":
            yield node["c"]
        elif kind in ("Space", "SoftBreak", "LineBreak"):
            yield " "
        elif kind in ("Code", "Math"):
            yield node["c"][1]
        elif "c" in node:
            yield from _strings(node["c"])


def _raw_html(raw: str) -> str:
    out = []
    for part in re.split(r"(<[^>]+>)", re.sub(r"<!--.*?-->", "", raw, flags=re.DOTALL)):
        tag = re.fullmatch(r"<(/?)([A-Za-z][\w-]*)[^>]*>", part)
        if not tag:
            out.append(_text(html.unescape(part)))
            continue
        closing, name = tag.group(1), tag.group(2).lower()
        if name in TAGFILTER:
            out.append(html.escape(part, quote=False))
        elif name == "br":
            out.append(LINE_BREAK)
        elif name in HTML_STYLES:
            out.append("</span>" if closing else f"<span style='{HTML_STYLES[name]}'>")
        elif name == "summary":
            # 折りたたみはOneNoteで再現できないため、本文を展開した状態の見出しにする。
            out.append("</span>" if closing else f"{BOLD}▼ ")
        # その他のタグ（details、divなど）は取り除き、中の文字だけを残す。
    return "".join(out)


def _image_size(data: bytes) -> tuple[int, int]:
    if data.startswith(b"\x89PNG"):
        return struct.unpack(">II", data[16:24])
    if data.startswith(b"GIF"):
        return struct.unpack("<HH", data[6:10])
    # JPEGはフレームヘッダ（SOFn）のマーカーを探して大きさを読む。
    i = 2
    while i + 9 < len(data):
        marker, length = data[i + 1], struct.unpack(">H", data[i + 2 : i + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[i + 5 : i + 9])
            return width, height
        i += 2 + length
    raise ValueError("JPEGの大きさを読み取れません")


def _image(url: str, page: _Page) -> str | None:
    """ローカルのPNG、JPEG、GIFを埋め込んだOEを返す。埋め込めない画像はNoneを返す。"""
    path = page.base_dir / unquote(url)
    image_format = IMAGE_FORMATS.get(path.suffix.lower())
    if "://" in url or image_format is None:
        return None
    data = path.read_bytes()
    width, height = _image_size(data)
    # 画素数をポイントに換算（96dpi）し、ページの幅に収まるよう縮める。
    scale = min(0.75, MAX_IMAGE_WIDTH / width)
    return (
        f'<one:OE><one:Image format="{image_format}">'
        f'<one:Size width="{width * scale:.1f}" height="{height * scale:.1f}" isSetByUser="true" />'
        f"<one:Data>{base64.b64encode(data).decode('ascii')}</one:Data>"
        "</one:Image></one:OE>"
    )


def _inlines(
    items: list[dict[str, Any]], page: _Page, images: list[tuple[str, str]]
) -> str:
    out: list[str] = []
    text: list[str] = []

    def flush() -> None:
        if text:
            out.append(_text("".join(text)))
            text.clear()

    for item in items:
        kind, content = item["t"], item.get("c")
        if kind == "Str":
            text.append(content)
            continue
        if kind == "Space":
            text.append(" ")
            continue
        if kind == "SoftBreak":
            text.append("\n")
            continue
        flush()
        if kind == "LineBreak":
            out.append(LINE_BREAK)
        elif kind in INLINE_STYLES:
            inner = _inlines(content, page, images)
            out.append(f"<span style='{INLINE_STYLES[kind]}'>{inner}</span>")
        elif kind in ("Code", "Math"):
            # OneNoteは数式のTeXを描画できないため、TeXのままコードとして表示する。
            out.append(_code_span(content[1]))
        elif kind == "Link":
            label, url = _inlines(content[1], page, images), content[2][0]
            # 文書内や他の手順書へのリンクはOneNoteでは辿れないため、文字列だけを残す。
            if url.startswith(LINK_SCHEMES):
                label = f'<a href="{html.escape(url)}">{label}</a>'
            out.append(label)
        elif kind == "Image":
            url = content[2][0]
            xml = _image(url, page)
            if xml:
                out.append(f"{IMAGE_MARK}{len(images)}{IMAGE_MARK}")
                images.append((xml, "".join(_strings(content[1]))))
            else:
                label = html.escape("".join(_strings(content[1])) or url, quote=False)
                if url.startswith(LINK_SCHEMES):
                    label = f'<a href="{html.escape(url)}">{label}</a>'
                out.append(label)
        elif kind == "Note":
            page.notes.append(content)
            out.append(f"<span style='vertical-align:super'>[{len(page.notes)}]</span>")
        elif kind == "RawInline":
            out.append(_raw_html(content[1]) if content[0] == "html" else "")
        elif kind == "Quoted":
            left, right = "“”" if content[0]["t"] == "DoubleQuote" else "‘’"
            out.append(left + _inlines(content[1], page, images) + right)
        elif kind == "SmallCaps":
            out.append(_inlines(content, page, images))
        elif kind in ("Span", "Cite"):
            out.append(_inlines(content[1], page, images))
        else:
            raise ValueError(f"未対応の行内要素です: {kind}")
    flush()
    return "".join(out)


def _paragraph(
    items: list[dict[str, Any]], style: int, page: _Page, align: str | None = None
) -> list[Node]:
    images: list[tuple[str, str]] = []
    fragment = _inlines(items, page, images)
    mark = re.compile(f"{IMAGE_MARK}(\\d+){IMAGE_MARK}")
    images_xml: list[Node] = [xml for xml, _ in images]
    if not mark.sub("", fragment).replace(LINE_BREAK, "").strip():
        return images_xml
    # OneNoteの段落（OE）は文字と画像を混在できない（スキーマで拒否される）ため、
    # 文中の画像は代替テキストで位置を示し、画像そのものは段落の後に並べる。
    fragment = mark.sub(
        lambda m: html.escape(f"［{images[int(m.group(1))][1] or '画像'}］"),
        fragment,
    )
    nodes: list[Node] = [
        {"html": line.strip(), "style": style, "children": [], "align": align}
        for line in fragment.split(LINE_BREAK)
        if line.strip()
    ]
    return nodes + images_xml


def _oe(
    fragment: str,
    style: int = STYLE_P,
    children: str = "",
    list_xml: str = "",
    align: str | None = None,
) -> str:
    align_attr = f' alignment="{align}"' if align else ""
    child_xml = f"<one:OEChildren>{children}</one:OEChildren>" if children else ""
    return (
        f'<one:OE quickStyleIndex="{style}"{align_attr}>{list_xml}'
        f"<one:T>{_cdata(fragment)}</one:T>{child_xml}</one:OE>"
    )


def _number_xml(number_format: str, restart: int | None) -> str:
    # 番号はOneNoteが振るため、リストの最初の項目でだけ開始番号を指定する。
    # フォントを指定しないと、OneNoteは番号をVerdanaで表示する。
    restart_attr = f' restartNumberingAt="{restart}"' if restart is not None else ""
    return (
        f'<one:List><one:Number numberSequence="0" numberFormat="{number_format}"'
        f' font="{BASE_FONT}" fontSize="11.0"{restart_attr} /></one:List>'
    )


def _render(nodes: list[Node]) -> str:
    return "".join(
        node
        if isinstance(node, str)
        else _oe(
            node["html"],
            node["style"],
            "".join(node["children"]),
            align=node.get("align"),
        )
        for node in nodes
    )


def _table(rows: list[tuple[list[str], str | None]], widths: list[float]) -> str:
    columns = "".join(
        f'<one:Column index="{i}" width="{w}" isLocked="true" />'
        for i, w in enumerate(widths)
    )
    xml_rows = "".join(
        "<one:Row>"
        + "".join(
            f"<one:Cell{f' shadingColor="{shading}"' if shading else ''}>"
            f"<one:OEChildren>{cell or _oe('')}</one:OEChildren></one:Cell>"
            for cell in cells
        )
        + "</one:Row>"
        for cells, shading in rows
    )
    return (
        '<one:OE><one:Table bordersVisible="true">'
        f"<one:Columns>{columns}</one:Columns>{xml_rows}</one:Table></one:OE>"
    )


def _box(content: str, width: float, shading: str) -> str:
    return _table([([content], shading)], [width])


def _code_block(lines: list[str]) -> str:
    # インデントは通常の空白のまま渡す。&nbsp;にすると行の高さが広がり、コピーした
    # コードにも通常の空白以外の文字が混ざるため。
    rendered = "".join(
        _oe(_jp(html.escape(line, quote=False)), STYLE_CODE) for line in lines or [""]
    )
    return _box(rendered, 560.0, "#F2F2F2")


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
            (f"［{groups[node_id]}］" if node_id in groups else "")
            + html.escape(labels[node_id], quote=False),
            list_xml=_number_xml("##.", 1 if n == 0 else None),
        )
        for n, node_id in enumerate(order)
    )
    return _oe("作業の流れ", children=items)


def _alert(kind: str, blocks: list[dict[str, Any]], page: _Page) -> str:
    # GitHubのアラート（> [!TIP] など）を、種類ごとの色で塗った1セルの表にする。
    label, color, shading = ALERTS[kind]
    title = _oe(f"<span style='font-weight:bold;color:{color}'>{label}</span>")
    return _box(title + _render(_blocks(blocks, page)), 600.0, shading)


def _list_items(
    items: list[list[dict[str, Any]]], page: _Page, ordered: list[Any] | None = None
) -> list[str]:
    xml = []
    for i, blocks in enumerate(items):
        nodes = _blocks(blocks, page)
        text, children = "", []
        # 項目の最初の段落を行頭記号の行にし、後続のブロックはその子要素にする。
        if nodes and isinstance(nodes[0], dict) and blocks[0]["t"] in ("Plain", "Para"):
            head = nodes.pop(0)
            text, children = head["html"], head["children"]
        if ordered:
            number_format = "##)" if ordered[2]["t"] == "OneParen" else "##."
            list_xml = _number_xml(number_format, ordered[0] if i == 0 else None)
        else:
            list_xml = '<one:List><one:Bullet bullet="2" /></one:List>'
        xml.append(
            _oe(text, children="".join(children) + _render(nodes), list_xml=list_xml)
        )
    return xml


def _table_block(content: list[Any], page: _Page) -> str:
    _, _, colspecs, head, bodies, foot = content
    aligns = [ALIGNMENTS.get(spec[0]["t"]) for spec in colspecs]
    rows = [(row, True) for row in head[1]]
    for body in bodies:
        rows += [(row, False) for row in body[2] + body[3]]
    rows += [(row, False) for row in foot[1]]
    weights = [1] * len(colspecs)
    xml_rows = []
    for row, is_header in rows:
        cells = []
        for k, cell in enumerate(row[1]):
            nodes = _blocks(cell[4], page)
            for node in nodes:
                if isinstance(node, dict):
                    node["align"] = aligns[k]
                    if is_header:
                        node["html"] = f"{BOLD}{node['html']}</span>"
            text = "".join(_strings(cell[4]))
            weights[k] = max(weights[k], sum(2 if ord(ch) > 0x7F else 1 for ch in text))
            cells.append(_render(nodes))
        xml_rows.append((cells, "#DEEAF6" if is_header else None))
    total = sum(weights)
    return _table(xml_rows, [max(80.0, round(620.0 * w / total, 1)) for w in weights])


def _raw_block(raw: str, page: _Page) -> list[Node]:
    align = re.search(r"align=[\"']?(center|right)", raw)
    fragment = LINE_BREAK.join(_raw_html(line) for line in raw.splitlines())
    return [
        {
            "html": line.strip(),
            "style": STYLE_P,
            "children": [],
            "align": align.group(1) if align else None,
        }
        for line in fragment.split(LINE_BREAK)
        if line.strip()
    ]


def _blocks(blocks: list[dict[str, Any]], page: _Page) -> list[Node]:
    out: list[Node] = []
    for block in blocks:
        kind, content = block["t"], block.get("c")
        if kind in ("Para", "Plain"):
            math = content[0] if len(content) == 1 else {}
            if math.get("t") == "Math" and math["c"][0]["t"] == "DisplayMath":
                out.append(_code_block(math["c"][1].strip("\n").split("\n")))
            else:
                out += _paragraph(content, STYLE_P, page)
        elif kind == "Header":
            for node in _paragraph(content[2], HEADING_STYLES[content[0]], page):
                if isinstance(node, dict):
                    node["html"] = f"{BOLD}{node['html']}</span>"
                out.append(node)
        elif kind == "CodeBlock":
            attr, code = content
            if "mermaid" in attr[1]:
                out.append(_mermaid_flow(code.splitlines()))
            else:
                out.append(_code_block(code.split("\n")))
        elif kind in ("BulletList", "OrderedList"):
            xml = (
                _list_items(content, page)
                if kind == "BulletList"
                else _list_items(content[1], page, content[0])
            )
            # OneNoteは行頭記号を本文の開始位置より左に置くため、直前の見出しや段落の子要素にして
            # 開始位置をそろえる。直前が表やコードのときは、空の段落を親にする。
            if not out or not isinstance(out[-1], dict):
                out.append({"html": "", "style": STYLE_P, "children": []})
            out[-1]["children"] += xml
        elif kind == "BlockQuote":
            out.append(_box(_render(_blocks(content, page)), 600.0, "#F6F8FA"))
        elif kind == "Div":
            classes, children = content[0][1], content[1]
            if classes and classes[0] in ALERTS:
                out.append(_alert(classes[0], children[1:], page))
            else:
                out += _blocks(children, page)
        elif kind == "HorizontalRule":
            out.append(_oe(RULE))
        elif kind == "Table":
            out.append(_table_block(content, page))
        elif kind == "RawBlock":
            if content[0] == "html":
                out += _raw_block(content[1], page)
        else:
            raise ValueError(f"未対応のブロック要素です: {kind}")
    return out


def _footnotes(page: _Page) -> list[Node]:
    nodes: list[Node] = [
        {"html": f"{BOLD}脚注</span>", "style": STYLE_H1, "children": []}
    ]
    n = 0
    # 脚注の中の脚注は変換中にpage.notesへ追加されるため、末尾まで順に処理する。
    while n < len(page.notes):
        note = _blocks(page.notes[n], page)
        n += 1
        if note and isinstance(note[0], dict):
            note[0]["html"] = f"[{n}] {note[0]['html']}"
        else:
            note.insert(0, {"html": f"[{n}]", "style": STYLE_P, "children": []})
        nodes += note
    return nodes


def _parse(markdown: str) -> dict[str, Any]:
    result = subprocess.run(
        ["pandoc", "--from", "gfm", "--to", "json"],
        input=markdown.encode("utf-8"),
        stdout=subprocess.PIPE,
        check=True,
    )
    return json.loads(result.stdout.decode("utf-8"))


def page_xml(markdown: str, base_dir: Path) -> tuple[str, str]:
    """MarkdownからOneNoteのページタイトルとページXMLを作る。画像はbase_dirから読む。"""
    document = _parse(markdown)
    title = None
    body = []
    skip_level = 0
    for block in document["blocks"]:
        if block["t"] == "Header":
            level, _, items = block["c"]
            text = "".join(_strings(items))
            if title is None and level == 1:
                title = text
                continue
            if not skip_level or level <= skip_level:
                # 目次のリンクはOneNoteでは辿れないため、ページのナビゲーションに任せる。
                skip_level = level if "目次" in text else 0
        if not skip_level:
            body.append(block)
    if title is None:
        if "title" not in document["meta"]:
            raise ValueError("ページタイトルにするレベル1の見出しがありません")
        title = "".join(_strings(document["meta"]["title"]))

    page = _Page(base_dir)
    nodes = _blocks(body, page)
    if page.notes:
        nodes += _footnotes(page)
    xml = (
        f'<one:Page xmlns:one="{NS}" ID="__PAGE_ID__">{STYLE_DEFS}'
        f'<one:Title><one:OE quickStyleIndex="0"><one:T>'
        f"{_cdata(_text(title))}</one:T></one:OE></one:Title>"
        f"<one:Outline><one:OEChildren>{_render(nodes)}</one:OEChildren>"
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
            title, xml = page_xml(path.read_text(encoding="utf-8"), path.parent)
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
