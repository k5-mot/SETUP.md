#!/usr/bin/env python3
"""docling-serveの非同期APIで文書をMarkdownへ変換する契約を回帰Testする。"""

from __future__ import annotations

import base64
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, ClassVar
from unittest import mock

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY_ROOT / ".agents" / "skills" / "docling2markdown" / "main.py"


def load_module() -> Any:
    """main.pyをModuleとして読み込む。"""
    spec = importlib.util.spec_from_file_location("docling2markdown", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeDoclingServe(BaseHTTPRequestHandler):
    """docling-serveの非同期変換APIを模倣する。"""

    requests: ClassVar[list[dict[str, Any]]] = []
    headers_seen: ClassVar[list[dict[str, str]]] = []
    fail_names: ClassVar[set[str]] = set()

    def log_message(self, *_: object) -> None:
        pass

    def reply(self, body: dict[str, Any]) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        length = int(self.headers["Content-Length"])
        body = json.loads(self.rfile.read(length))
        self.requests.append(body)
        self.headers_seen.append(dict(self.headers))
        task_id = str(len(self.requests) - 1)
        self.reply({"task_id": task_id, "task_status": "pending"})

    def do_GET(self) -> None:
        task_id = self.path.rsplit("/", 1)[-1]
        body = self.requests[int(task_id)]
        source = body["sources"][0]
        name = source["filename"] if source["kind"] == "file" else source["url"]
        failed = any(fail in name for fail in self.fail_names)
        if self.path.startswith("/v1/status/poll/"):
            status = "failure" if failed else "success"
            self.reply({"task_id": task_id, "task_status": status})
            return
        self.reply(
            {
                "status": "success",
                "document": {
                    "md_content": f"# {name}\n",
                    "json_content": {"name": name},
                    "html_content": None,
                },
                "errors": [],
            }
        )


class Docling2MarkdownTest(unittest.TestCase):
    """docling2markdownの要求と出力を検証する。"""

    def setUp(self) -> None:
        FakeDoclingServe.requests.clear()
        FakeDoclingServe.headers_seen.clear()
        FakeDoclingServe.fail_names = set()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeDoclingServe)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        (self.root / "sample.pdf").write_bytes(b"%PDF-1.7 sample")
        self.options = self.root / "options.json"
        self.options.write_text(
            json.dumps(
                {
                    "to_formats": ["md", "json"],
                    "headers": {"Authorization": "Bearer ${TEST_KEY}"},
                    "prompt": "Cost is $5",
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.temporary.cleanup()

    def run_script(
        self, *args: str, env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        url = f"http://127.0.0.1:{self.server.server_port}"
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                *args,
                "--output-dir",
                "out",
                "--url",
                url,
                "--options",
                str(self.options),
                "--poll-interval",
                "0.01",
            ],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "TEST_KEY": "secret", **(env or {})},
            check=False,
        )

    def test_local_file_is_sent_as_base64_and_outputs_are_written(self) -> None:
        result = self.run_script("sample.pdf", env={"DOCLING_API_KEY": "server-key"})

        self.assertEqual(result.returncode, 0, result.stderr)
        body = FakeDoclingServe.requests[0]
        source = body["sources"][0]
        self.assertEqual(source["kind"], "file")
        self.assertEqual(source["filename"], "sample.pdf")
        self.assertEqual(base64.b64decode(source["base64_string"]), b"%PDF-1.7 sample")
        self.assertEqual(FakeDoclingServe.headers_seen[0]["X-Api-Key"], "server-key")
        out = self.root / "out"
        self.assertEqual((out / "sample.md").read_text("utf-8"), "# sample.pdf\n")
        self.assertEqual(
            json.loads((out / "sample.json").read_text("utf-8")),
            {"name": "sample.pdf"},
        )
        self.assertFalse((out / "sample.html").exists())

    def test_environment_placeholders_are_expanded_and_dollar_text_is_kept(
        self,
    ) -> None:
        result = self.run_script("sample.pdf")

        self.assertEqual(result.returncode, 0, result.stderr)
        options = FakeDoclingServe.requests[0]["options"]
        self.assertEqual(options["headers"]["Authorization"], "Bearer secret")
        self.assertEqual(options["prompt"], "Cost is $5")

    def test_url_is_sent_as_http_source(self) -> None:
        result = self.run_script("https://example.com/files/report.pdf")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            FakeDoclingServe.requests[0]["sources"],
            [{"kind": "http", "url": "https://example.com/files/report.pdf"}],
        )
        self.assertTrue((self.root / "out" / "report.md").exists())

    def test_url_without_extension_keeps_dotted_name(self) -> None:
        result = self.run_script("https://arxiv.org/pdf/2206.01062")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / "out" / "2206.01062.md").exists())

    def test_failed_task_is_reported_and_other_sources_continue(self) -> None:
        (self.root / "broken.pdf").write_bytes(b"broken")
        FakeDoclingServe.fail_names = {"broken"}

        result = self.run_script("broken.pdf", "sample.pdf")

        self.assertEqual(result.returncode, 1)
        self.assertIn("failed source=broken.pdf", result.stderr)
        self.assertIn("converted=1 failed=1", result.stderr)
        self.assertTrue((self.root / "out" / "sample.md").exists())

    def test_missing_environment_variable_fails_before_sending(self) -> None:
        env = {key: value for key, value in os.environ.items() if key != "TEST_KEY"}
        url = f"http://127.0.0.1:{self.server.server_port}"
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "sample.pdf",
                "-o",
                "out",
                "--url",
                url,
                "--options",
                str(self.options),
            ],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=False,
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn("TEST_KEY", result.stderr)
        self.assertEqual(FakeDoclingServe.requests, [])

    def test_missing_input_and_duplicate_names_are_rejected(self) -> None:
        (self.root / "other").mkdir()
        (self.root / "other" / "sample.pdf").write_bytes(b"%PDF")

        missing = self.run_script("missing.pdf")
        duplicate = self.run_script("sample.pdf", "other/sample.pdf")

        self.assertEqual(missing.returncode, 2)
        self.assertIn("not found: missing.pdf", missing.stderr)
        self.assertEqual(duplicate.returncode, 2)
        self.assertIn("share an output name: sample", duplicate.stderr)
        self.assertEqual(FakeDoclingServe.requests, [])


class LocalEnvironmentTest(unittest.TestCase):
    """サーバー未指定時のローカル変換の準備を検証する。"""

    def setUp(self) -> None:
        self.module = load_module()
        self.temporary = tempfile.TemporaryDirectory()
        self.venv = Path(self.temporary.name) / "venv"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def fake_run(self, command: list[str], **_: object) -> None:
        # venvの作成時に、仮想環境のPythonがある状態を再現する。
        if command[1:3] == ["-m", "venv"]:
            python = self.module.venv_python(self.venv)
            python.parent.mkdir(parents=True)
            python.write_text("", encoding="utf-8")

    def test_cpu_torch_is_installed_before_docling_and_only_once(self) -> None:
        with mock.patch.object(
            self.module.subprocess, "run", side_effect=self.fake_run
        ) as run:
            python = self.module.ensure_local_env(self.venv)
            self.module.ensure_local_env(self.venv)

        commands = [call.args[0] for call in run.call_args_list]
        self.assertEqual(len(commands), 3)
        self.assertEqual(commands[0][1:], ["-m", "venv", str(self.venv)])
        torch, docling = commands[1], commands[2]
        self.assertEqual(torch[0], str(python))
        self.assertIn("torch==2.16.0", torch)
        self.assertEqual(
            torch[torch.index("--index-url") + 1],
            "https://download.pytorch.org/whl/cpu",
        )
        self.assertIn("docling==2.159.1", docling)
        self.assertIn("docling-jobkit==3.11.0", docling)
        self.assertNotIn("--index-url", docling)

    def test_changed_packages_are_installed_again(self) -> None:
        with mock.patch.object(
            self.module.subprocess, "run", side_effect=self.fake_run
        ):
            self.module.ensure_local_env(self.venv)
        (self.venv / self.module.INSTALLED_MARKER).write_text("old", encoding="utf-8")
        with mock.patch.object(self.module.subprocess, "run") as run:
            self.module.ensure_local_env(self.venv)

        self.assertEqual(run.call_count, 3)

    def parse(self, *args: str) -> Any:
        env = {
            "OPENAI_BASE_URL": "http://llm",
            "OPENAI_API_KEY": "key",
            "OPENAI_MODEL": "model",
        }
        with (
            mock.patch.dict(os.environ, env),
            mock.patch.object(
                sys, "argv", ["main.py", str(SCRIPT), "-o", "out", *args]
            ),
        ):
            os.environ.pop("DOCLING_SERVER_URL", None)
            return self.module.parse_args()

    def test_local_conversion_uses_easyocr_by_default(self) -> None:
        args = self.parse()

        self.assertIsNone(args.url)
        self.assertEqual(args.options_data["ocr_preset"], "easyocr")
        self.assertEqual(args.options_data["ocr_lang"], ["ja", "en"])

    def test_server_conversion_keeps_options_file(self) -> None:
        args = self.parse("--url", "http://docling")

        self.assertEqual(args.options_data["ocr_preset"], "tesseract")
        self.assertEqual(args.options_data["ocr_lang"], ["jpn", "jpn_vert", "eng"])


if __name__ == "__main__":
    unittest.main()
