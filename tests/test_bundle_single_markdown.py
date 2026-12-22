#!/usr/bin/env python3
"""複数のディレクトリとファイルを1つのMarkdownに束ねる契約を回帰Testする。"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY_ROOT / ".agents" / "skills" / "bundle-single-markdown" / "main.py"


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """bundle-single-markdownを実行し、結果を返す。"""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class BundleMarkdownTest(unittest.TestCase):
    """bundle-single-markdownの出力を検証する。"""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        (self.root / "src" / "lib").mkdir(parents=True)
        (self.root / "src" / "main.py").write_text("print('main')\n", encoding="utf-8")
        (self.root / "src" / "lib" / "util.ps1").write_text(
            "Write-Output 'util'", encoding="utf-8"
        )
        (self.root / "src" / "image.bin").write_bytes(b"\x89PNG\0data")
        (self.root / "notes.md").write_text(
            "# Notes\n\n```python\nprint('nested')\n```\n", encoding="utf-8"
        )

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def bundle(self, *args: str) -> str:
        """束ねたMarkdownを返す。"""
        result = run(self.root, *args, "--output", "out/bundle.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        return (self.root / "out" / "bundle.md").read_text(encoding="utf-8")

    def test_directories_and_files_become_sections_in_input_order(self) -> None:
        text = self.bundle("notes.md", "src", "--title", "Sample")

        self.assertTrue(text.startswith("# Sample\n"))
        self.assertLess(text.index("## notes.md"), text.index("## src/lib/util.ps1"))
        self.assertLess(text.index("## src/lib/util.ps1"), text.index("## src/main.py"))
        self.assertIn("```python\nprint('main')\n```", text)
        self.assertIn("```powershell\nWrite-Output 'util'\n```", text)

    def test_tree_lists_directories_before_files(self) -> None:
        text = self.bundle("src", "notes.md")

        self.assertIn(
            "```text\n├─ src\n│  ├─ lib\n│  │  └─ util.ps1\n│  └─ main.py\n└─ notes.md\n```",
            text,
        )

    def test_sections_follow_the_tree_order_on_every_os(self) -> None:
        (self.root / "src" / "Z.py").write_text("z = 1\n", encoding="utf-8")

        text = self.bundle("src")

        self.assertLess(text.index("## src/lib/util.ps1"), text.index("## src/Z.py"))
        self.assertLess(text.index("## src/Z.py"), text.index("## src/main.py"))
        self.assertIn("   ├─ Z.py\n   └─ main.py", text)

    def test_fence_is_longer_than_backticks_in_the_file(self) -> None:
        text = self.bundle("notes.md")

        self.assertIn("````markdown\n# Notes\n\n```python\n", text)
        self.assertIn("```\n````\n", text)

    def test_binary_and_large_files_are_listed_as_skipped(self) -> None:
        text = self.bundle("src", "--max-bytes", "10")

        self.assertIn("## Skipped files", text)
        self.assertIn("- `src/image.bin` (binary)", text)
        self.assertIn("- `src/lib/util.ps1` (19 bytes, over --max-bytes)", text)
        self.assertNotIn("## src/image.bin", text)

    def test_exclude_patterns_and_duplicates_are_removed(self) -> None:
        text = self.bundle("src", "src/main.py", "--exclude", "*.ps1")

        self.assertEqual(text.count("## src/main.py"), 1)
        self.assertNotIn("util.ps1", text)

    def test_gitignore_is_respected_in_a_git_repository(self) -> None:
        subprocess.run(["git", "init", "--quiet"], cwd=self.root, check=True)
        (self.root / ".gitignore").write_text("lib/\n", encoding="utf-8")

        text = self.bundle("src")

        self.assertIn("## src/main.py", text)
        self.assertNotIn("util.ps1", text)

    def test_missing_input_fails_without_output(self) -> None:
        result = run(self.root, "missing", "--output", "out/bundle.md")

        self.assertEqual(result.returncode, 2)
        self.assertIn("not found: missing", result.stderr)
        self.assertFalse((self.root / "out" / "bundle.md").exists())


if __name__ == "__main__":
    unittest.main()
