#!/usr/bin/env python3
"""英語原文と日本語訳文のDocling JSONから翻訳レビューの対象を作り、レビュー結果を検証して報告書にする。"""

from __future__ import annotations

import argparse
import html
import json
import sys
import time
from pathlib import Path
from typing import Any

# 訳者が追加した要素は原文に対応しないため、対応付けとレビューの対象から除く。
TRANSLATOR_NOTE_PREFIXES = ("コラム：", "訳注：", "訳者注：", "補足：")
# 本文として扱うDoclingのラベル。ページのヘッダーやフッターはfurnitureにあり、bodyには現れない。
TEXT_LABELS = {
    "title",
    "section_header",
    "text",
    "paragraph",
    "list_item",
    "caption",
    "footnote",
    "code",
    "formula",
    "reference",
}
CATEGORIES = {
    "mistranslation",
    "omission",
    "addition",
    "number",
    "terminology",
    "untranslated",
    "fluency",
    "other",
}
SEVERITIES = ("error", "warning", "info")
VERDICTS = {"correct", "issue"}


def _resolve(document: dict[str, Any], ref: str) -> dict[str, Any]:
    _, collection, index = ref.split("/")
    return document[collection][int(index)]


def _page(item: dict[str, Any]) -> int | None:
    provenance = item.get("prov") or []
    return provenance[0].get("page_no") if provenance else None


def _inline_text(document: dict[str, Any], group: dict[str, Any]) -> str:
    parts = []
    for child in group.get("children", []):
        item = _resolve(document, child["$ref"])
        if "text" in item:
            parts.append(item["text"])
        else:
            parts.append(_inline_text(document, item))
    return " ".join(part for part in parts if part)


def extract(document: dict[str, Any], prefix: str) -> list[dict[str, Any]]:
    """Docling JSONの本文を読み順にたどり、IDを振ったレビュー対象の一覧を返す。"""
    segments: list[dict[str, Any]] = []
    section = ""

    def add(kind: str, text: str, page: int | None) -> None:
        text = " ".join(text.split())
        if not text:
            return
        segment = {
            "id": f"{prefix}{len(segments) + 1:04d}",
            "page": page,
            "kind": kind,
            "section": section,
            "text": text,
        }
        if prefix == "T" and text.startswith(TRANSLATOR_NOTE_PREFIXES):
            segment["translator_note"] = True
        segments.append(segment)

    def visit(ref: str) -> None:
        nonlocal section
        item = _resolve(document, ref)
        kind = item.get("label", "")
        if ref.startswith("#/groups/"):
            # inlineグループは1つの段落を装飾ごとに分けたものなので、1つの対象にまとめる。
            if kind == "inline":
                first = item.get("children") or [{}]
                page = _page(_resolve(document, first[0]["$ref"])) if first[0] else None
                add("text", _inline_text(document, item), page)
                return
            for child in item.get("children", []):
                visit(child["$ref"])
            return
        if ref.startswith("#/tables/"):
            # 行ごとに対象にする。表全体では長すぎ、セルごとでは見出しとの関係が分からないため。
            for row in item.get("data", {}).get("grid", []):
                cells = [" ".join(cell.get("text", "").split()) for cell in row]
                add("table_row", " | ".join(cells), _page(item))
            return
        if kind in TEXT_LABELS:
            if kind in {"title", "section_header"}:
                section = " ".join(item.get("text", "").split())
            add(kind, item.get("text", ""), _page(item))
        for child in item.get("children", []):
            visit(child["$ref"])

    for child in document.get("body", {}).get("children", []):
        visit(child["$ref"])
    return segments


def _segment_lines(title: str, segments: list[dict[str, Any]]) -> list[str]:
    lines = [f"## {title}"]
    section = None
    for segment in segments:
        if segment["section"] != section:
            section = segment["section"]
            lines += ["", f"### {section or '(before the first heading)'}", ""]
        note = " translator_note" if segment.get("translator_note") else ""
        lines.append(
            f"- {segment['id']} [p.{segment['page']} {segment['kind']}{note}] "
            f"{segment['text']}"
        )
    return lines


def write_segments(
    source: Path, translation: Path, output_dir: Path
) -> tuple[Path, Path, dict[str, list[dict[str, Any]]]]:
    """原文と訳文のレビュー対象を、JSONとエージェントが読むMarkdownに書き出す。"""
    segments = {
        "source": extract(json.loads(source.read_text("utf-8")), "S"),
        "translation": extract(json.loads(translation.read_text("utf-8")), "T"),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "segments.json"
    json_path.write_text(
        json.dumps(segments, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    lines = [
        "# Review segments",
        "",
        f"- Source: {source.name}",
        f"- Translation: {translation.name}",
        "",
        *_segment_lines("Source (English)", segments["source"]),
        "",
        *_segment_lines("Translation (Japanese)", segments["translation"]),
    ]
    markdown_path = output_dir / "segments.md"
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return json_path, markdown_path, segments


def validate(segments: dict[str, Any], review: dict[str, Any]) -> list[str]:
    """レビュー結果の参照IDと値を検証し、問題の一覧を返す。"""
    errors: list[str] = []
    source_ids = {s["id"] for s in segments["source"]}
    notes = {s["id"] for s in segments["translation"] if s.get("translator_note")}
    translation_ids = {s["id"] for s in segments["translation"]} - notes
    seen = {"source": [], "translation": []}

    for index, group in enumerate(review.get("groups", [])):
        where = f"groups[{index}]"
        for side, known in (("source", source_ids), ("translation", translation_ids)):
            ids = group.get(side) or []
            if not ids:
                errors.append(f"{where}.{side} is empty")
            for segment_id in ids:
                if segment_id not in known:
                    errors.append(f"{where}.{side} has unknown id {segment_id}")
            seen[side] += ids
        if group.get("verdict") not in VERDICTS:
            errors.append(f"{where}.verdict must be correct or issue")
        findings = group.get("findings") or []
        if (group.get("verdict") == "issue") != bool(findings):
            errors.append(f"{where} needs findings exactly when verdict is issue")
        for number, finding in enumerate(findings):
            at = f"{where}.findings[{number}]"
            if finding.get("category") not in CATEGORIES:
                errors.append(f"{at}.category must be one of {sorted(CATEGORIES)}")
            if finding.get("severity") not in SEVERITIES:
                errors.append(f"{at}.severity must be one of {list(SEVERITIES)}")
            if not str(finding.get("message") or "").strip():
                errors.append(f"{at}.message is empty")

    for side, key, known in (
        ("source", "source_only", source_ids),
        ("translation", "translation_only", translation_ids),
    ):
        for index, item in enumerate(review.get(key, [])):
            if item.get("id") not in known:
                errors.append(f"{key}[{index}] has unknown id {item.get('id')}")
            if not str(item.get("reason") or "").strip():
                errors.append(f"{key}[{index}].reason is empty")
            if item.get("severity", "error") not in SEVERITIES:
                errors.append(
                    f"{key}[{index}].severity must be one of {list(SEVERITIES)}"
                )
            seen[side].append(item.get("id"))

    for side, known in (("source", source_ids), ("translation", translation_ids)):
        duplicates = sorted({i for i in seen[side] if seen[side].count(i) > 1})
        missing = sorted(known - set(seen[side]))
        if duplicates:
            errors.append(f"{side} ids used more than once: {', '.join(duplicates)}")
        if missing:
            errors.append(f"{side} ids not reviewed: {', '.join(missing)}")
    return errors


def _cell(*texts: str | None) -> str:
    # 原文の<name>などがHTMLのタグとして解釈されないよう、文字参照にしてから結合する。
    escaped = [
        html.escape(text or "", quote=False).replace("|", "\\|") for text in texts
    ]
    return "<br>".join(escaped).replace("\n", "<br>")


def render(segments: dict[str, Any], review: dict[str, Any]) -> str:
    """検証済みのレビュー結果から、日本語の報告書Markdownを作る。"""
    by_id = {s["id"]: s for side in segments.values() for s in side}

    def text(ids: list[str]) -> str:
        return _cell(*(by_id[i]["text"] for i in ids))

    def pages(ids: list[str]) -> str:
        return ",".join(sorted({str(by_id[i]["page"]) for i in ids}, key=str))

    rows = []
    for group in review.get("groups", []):
        for finding in group.get("findings") or []:
            rows.append((group, finding))
    for item in review.get("source_only", []):
        rows.append(
            (
                {"source": [item["id"]], "translation": []},
                {
                    "category": "omission",
                    "severity": item.get("severity", "error"),
                    "message": item["reason"],
                    "suggestion": item.get("suggestion"),
                },
            )
        )
    rows.sort(key=lambda row: SEVERITIES.index(row[1]["severity"]))
    counts = {severity: 0 for severity in SEVERITIES}
    for _, finding in rows:
        counts[finding["severity"]] += 1
    lines = [
        "# 🔎 翻訳レビュー結果",
        "",
        "## 📊 概要",
        "",
        "| 項目 | 件数 |",
        "| --- | --- |",
        f"| 原文の要素 | {len(segments['source'])} |",
        f"| 訳文の要素 | {len(segments['translation'])} |",
        f"| 対応付けた組 | {len(review.get('groups', []))} |",
        f"| 指摘（error） | {counts['error']} |",
        f"| 指摘（warning） | {counts['warning']} |",
        f"| 指摘（info） | {counts['info']} |",
        "",
        "## 📝 指摘一覧",
        "",
    ]
    if rows:
        lines += [
            "| No. | 重要度 | 分類 | 原文（ページ） | 訳文（ページ） | 指摘 | 修正案 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for number, (group, finding) in enumerate(rows, 1):
            source = group["source"]
            translation = group["translation"]
            lines.append(
                f"| {number} | {finding['severity']} | {finding['category']} "
                f"| {text(source)}（p.{pages(source)}） "
                f"| {text(translation) if translation else '（訳なし）'}"
                f"{f'（p.{pages(translation)}）' if translation else ''} "
                f"| {_cell(finding['message'])} | {_cell(finding.get('suggestion'))} |"
            )
    else:
        lines.append("なし")
    extras = review.get("translation_only", [])
    notes = [s for s in segments["translation"] if s.get("translator_note")]
    lines += ["", "## ➕ 原文に対応しない訳文", ""]
    if extras or notes:
        lines += ["| 訳文（ページ） | 理由 |", "| --- | --- |"]
        lines += [
            f"| {_cell(by_id[item['id']]['text'])}（p.{by_id[item['id']]['page']}） "
            f"| {_cell(item['reason'])} |"
            for item in extras
        ]
        lines += [
            f"| {_cell(note['text'])}（p.{note['page']}） | 訳者による補足のため、レビューの対象外 |"
            for note in notes
        ]
    else:
        lines.append("なし")
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    """コマンドライン引数を解釈する。"""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    segments = commands.add_parser("segments", help="レビュー対象の一覧を作る")
    segments.add_argument("source", type=Path, help="英語原文のDocling JSON")
    segments.add_argument("translation", type=Path, help="日本語訳文のDocling JSON")
    segments.add_argument("--output-dir", "-o", type=Path, required=True)
    report = commands.add_parser("report", help="レビュー結果を検証して報告書にする")
    report.add_argument("segments", type=Path, help="segmentsで作ったsegments.json")
    report.add_argument("review", type=Path, help="エージェントが書いたreview.json")
    report.add_argument("--output", "-o", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    """サブコマンドを実行する。検証に失敗した場合は1を返す。"""
    args = parse_args()
    started = time.perf_counter()
    if args.command == "segments":
        json_path, markdown_path, segments = write_segments(
            args.source, args.translation, args.output_dir
        )
        print(
            f"review-translation segments source={len(segments['source'])} "
            f"translation={len(segments['translation'])} json={json_path} "
            f"markdown={markdown_path} "
            f"elapsed_seconds={time.perf_counter() - started:.3f}",
            file=sys.stderr,
        )
        return 0
    segments = json.loads(args.segments.read_text("utf-8"))
    try:
        review = json.loads(args.review.read_text("utf-8"))
    except json.JSONDecodeError as error:
        print(f"invalid review json: {error}", file=sys.stderr)
        return 1
    errors = validate(segments, review)
    for error in errors:
        print(f"invalid {error}", file=sys.stderr)
    if errors:
        print(f"review-translation report errors={len(errors)}", file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(segments, review), encoding="utf-8", newline="\n")
    print(
        f"review-translation report output={args.output} errors=0 "
        f"elapsed_seconds={time.perf_counter() - started:.3f}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
