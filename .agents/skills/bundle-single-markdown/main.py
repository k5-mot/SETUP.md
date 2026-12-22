#!/usr/bin/env python3
"""指定したディレクトリとファイルを、AIに渡せる1つのMarkdownにまとめる。"""

from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

LANGUAGES = {
    ".bat": "bat",
    ".c": "c",
    ".cmd": "bat",
    ".cpp": "cpp",
    ".cs": "csharp",
    ".css": "css",
    ".csv": "csv",
    ".go": "go",
    ".h": "c",
    ".html": "html",
    ".ini": "ini",
    ".java": "java",
    ".js": "javascript",
    ".json": "json",
    ".jsx": "jsx",
    ".kt": "kotlin",
    ".lua": "lua",
    ".md": "markdown",
    ".mjs": "javascript",
    ".ps1": "powershell",
    ".psm1": "powershell",
    ".py": "python",
    ".rb": "ruby",
    ".rs": "rust",
    ".sh": "bash",
    ".sql": "sql",
    ".toml": "toml",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".txt": "text",
    ".xml": "xml",
    ".yaml": "yaml",
    ".yml": "yaml",
}
FILE_NAMES = {"Dockerfile": "dockerfile", "Makefile": "makefile"}
DEFAULT_MAX_BYTES = 1_000_000
BACKTICKS = re.compile(r"`+")


def _display(path: Path) -> str:
    """カレントディレクトリからの相対パスを、OSによらずスラッシュ区切りで返す。"""
    try:
        return path.relative_to(Path.cwd()).as_posix()
    except ValueError:
        return path.as_posix()


def _tree_order(directory: Path) -> Callable[[Path], tuple[tuple[int, str], ...]]:
    """ツリーと同じく、各階層でディレクトリをファイルより先に並べる並び順を返す。"""

    def key(path: Path) -> tuple[tuple[int, str], ...]:
        # Windowsのパス比較は大文字と小文字を区別しないため、文字列で比較してOSによらず揃える。
        *folders, name = path.relative_to(directory).parts
        return (*((0, folder) for folder in folders), (1, name))

    return key


def _directory_files(directory: Path) -> list[Path]:
    """ディレクトリ配下のファイルを返す。Gitの管理下では.gitignoreに従う。"""
    try:
        result = subprocess.run(
            [
                "git",
                "-C",
                str(directory),
                "ls-files",
                "--cached",
                "--others",
                "--exclude-standard",
                "-z",
            ],
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        # Gitがない、またはGitの管理外の場合は、隠しファイルとキャッシュだけを除いて走査する。
        return sorted(
            (
                path
                for path in directory.rglob("*")
                if path.is_file()
                and not any(
                    part.startswith(".") or part == "__pycache__"
                    for part in path.relative_to(directory).parts
                )
            ),
            key=_tree_order(directory),
        )
    names = result.stdout.decode("utf-8").split("\0")
    # 削除済みでまだコミットしていないファイルもls-filesには表示されるため、存在するものに絞る。
    return sorted(
        (path for name in names if name and (path := directory / name).is_file()),
        key=_tree_order(directory),
    )


def collect(inputs: list[Path], excludes: list[str], output: Path) -> list[Path]:
    """入力の順に対象ファイルを集め、重複と除外パターンに一致するものを除く。"""
    files: list[Path] = []
    seen = {output.resolve()}
    for item in inputs:
        candidates = _directory_files(item) if item.is_dir() else [item]
        for path in candidates:
            resolved = path.resolve()
            display = _display(resolved)
            if resolved in seen or any(
                fnmatch.fnmatch(display, pattern) or fnmatch.fnmatch(path.name, pattern)
                for pattern in excludes
            ):
                continue
            seen.add(resolved)
            files.append(resolved)
    return files


def read_text(path: Path, max_bytes: int) -> tuple[str | None, str]:
    """本文と、読めなかった場合の理由を返す。"""
    data = path.read_bytes()
    if len(data) > max_bytes:
        return None, f"{len(data):,} bytes, over --max-bytes"
    if b"\0" in data:
        return None, "binary"
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "not UTF-8"
    return text.replace("\r\n", "\n").replace("\r", "\n"), ""


def tree(paths: list[str]) -> str:
    """パスの一覧を、罫線で描いたディレクトリツリーにする。"""
    root: dict[str, dict] = {}
    for path in paths:
        node = root
        for part in path.split("/"):
            node = node.setdefault(part, {})

    lines: list[str] = []

    def walk(node: dict[str, dict], prefix: str) -> None:
        # ディレクトリをファイルより先に並べる。
        names = sorted(node, key=lambda name: (not node[name], name))
        for index, name in enumerate(names):
            last = index == len(names) - 1
            lines.append(f"{prefix}{'└─ ' if last else '├─ '}{name}")
            walk(node[name], prefix + ("   " if last else "│  "))

    walk(root, "")
    return "\n".join(lines)


def fence(text: str) -> str:
    """本文中のバッククォートより長いコードフェンスを返す。"""
    longest = max((len(run) for run in BACKTICKS.findall(text)), default=0)
    return "`" * max(3, longest + 1)


def bundle(files: list[Path], title: str, max_bytes: int) -> tuple[str, list[str]]:
    """Markdownの本文と、読み飛ばしたファイルの一覧を返す。"""
    sections: list[str] = []
    included: list[str] = []
    skipped: list[str] = []
    for path in files:
        display = _display(path)
        text, reason = read_text(path, max_bytes)
        if text is None:
            skipped.append(f"- `{display}` ({reason})")
            continue
        included.append(display)
        language = FILE_NAMES.get(path.name, LANGUAGES.get(path.suffix.lower(), ""))
        marker = fence(text)
        body = text if text.endswith("\n") or not text else text + "\n"
        sections.append(f"## {display}\n\n{marker}{language}\n{body}{marker}\n")

    parts = [f"# {title}\n", f"## Files\n\n```text\n{tree(included)}\n```\n"]
    if skipped:
        parts.append("## Skipped files\n\n" + "\n".join(skipped) + "\n")
    parts.extend(sections)
    return "\n".join(parts), skipped


def main() -> int:
    """コマンドライン引数を解釈し、Markdownを書き出す。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths", nargs="+", type=Path, help="束ねるディレクトリまたはファイル"
    )
    parser.add_argument(
        "--output", "-o", type=Path, required=True, help="書き出すMarkdown"
    )
    parser.add_argument("--title", default="Bundle", help="レベル1見出しにする題名")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATTERN",
        help="除外するパスまたはファイル名のglobパターン（複数指定可）",
    )
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_BYTES,
        help=f"これより大きいファイルは本文を含めない（既定: {DEFAULT_MAX_BYTES}）",
    )
    args = parser.parse_args()

    started = time.perf_counter()
    missing = [str(path) for path in args.paths if not path.exists()]
    if missing:
        parser.error(f"not found: {', '.join(missing)}")
    files = collect(args.paths, args.exclude, args.output)
    if not files:
        parser.error("no files to bundle")
    markdown, skipped = bundle(files, args.title, args.max_bytes)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(markdown, encoding="utf-8", newline="\n")
    print(
        f"bundle files={len(files) - len(skipped)} skipped={len(skipped)} "
        f"output={args.output} elapsed_seconds={time.perf_counter() - started:.3f}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
