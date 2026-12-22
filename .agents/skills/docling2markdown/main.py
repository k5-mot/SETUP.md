#!/usr/bin/env python3
"""docling-serveまたはローカルのDoclingでPDFなどの文書を変換し、MarkdownとJSONを書き出す。"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

# サーバーを指定しない場合に使う、ローカル変換専用の仮想環境と導入するPackage。
LOCAL_VENV = Path.home() / ".cache" / "docling2markdown" / "venv"
# PyPIのLinux向けtorchはCUDA版になるため、CPU版の索引から先に導入してからDoclingを入れる。
TORCH_CPU_INDEX = "https://download.pytorch.org/whl/cpu"
TORCH_PACKAGES = ["torch==2.16.0", "torchvision==0.29.2"]
DOCLING_PACKAGES = ["docling==2.159.1", "docling-jobkit==3.11.0", "easyocr==1.7.2"]
INSTALLED_MARKER = "docling2markdown-packages.txt"
# Tesseractは別途インストールが必要なため、ローカル変換の既定ではtorchで動くEasyOCRを使う。
LOCAL_OCR = {"ocr_preset": "easyocr", "ocr_lang": ["ja", "en"]}
DEFAULT_OPTIONS = Path(__file__).with_name("options.json")
PLACEHOLDER = re.compile(r"\$\{(\w+)\}")
EXTENSION = re.compile(r"\.[A-Za-z]\w*$")
# to_formatsで要求できる形式と、結果のフィールドおよび拡張子の対応。
OUTPUTS = {
    "md_content": ".md",
    "json_content": ".json",
    "html_content": ".html",
    "text_content": ".txt",
    "doctags_content": ".doctags",
}
# document_timeoutを超えても、キュー待ちと結果の取得に必要な猶予を残す。
TIMEOUT_MARGIN_SECONDS = 600
REQUEST_TIMEOUT_SECONDS = 300


class ConversionError(Exception):
    """1つの文書の変換に失敗したことを表す。"""


def expand(value: Any) -> Any:
    """文字列中の${NAME}を環境変数の値で置き換える。"""
    if isinstance(value, dict):
        return {key: expand(item) for key, item in value.items()}
    if isinstance(value, list):
        return [expand(item) for item in value]
    if isinstance(value, str):
        # string.Templateは$単体も解釈するため、プロンプト中の$を壊さないよう${NAME}だけを対象にする。
        def replace(match: re.Match[str]) -> str:
            name = match.group(1)
            if name not in os.environ:
                msg = f"environment variable {name} is not set"
                raise KeyError(msg)
            return os.environ[name]

        return PLACEHOLDER.sub(replace, value)
    return value


def is_url(source: str) -> bool:
    """入力がHTTPまたはHTTPSのURLかを返す。"""
    return urlparse(source).scheme in {"http", "https"}


def stem(source: str) -> str:
    """出力ファイル名の基になる名前を返す。"""
    if is_url(source):
        name = Path(unquote(urlparse(source).path)).name
        # arXivの2206.01062のような末尾は拡張子ではないため、英字で始まる拡張子だけを除く。
        return EXTENSION.sub("", name) or "document"
    return Path(source).stem


def request_body(source: str, options: dict[str, Any]) -> dict[str, Any]:
    """変換要求のJSONを返す。ローカルファイルはBase64で埋め込む。"""
    if is_url(source):
        return {"options": options, "sources": [{"kind": "http", "url": source}]}
    data = base64.b64encode(Path(source).read_bytes()).decode("ascii")
    file_source = {"kind": "file", "base64_string": data, "filename": Path(source).name}
    return {"options": options, "sources": [file_source]}


class Client:
    """docling-serveの非同期変換APIを呼び出す。"""

    def __init__(self, base_url: str, api_key: str | None) -> None:
        self.base_url = base_url.rstrip("/")
        self.headers = {"Content-Type": "application/json"}
        if api_key:
            self.headers["X-Api-Key"] = api_key

    def call(self, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        """APIを呼び出し、JSONの応答を返す。"""
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path, data=data, headers=self.headers
        )
        try:
            with urllib.request.urlopen(
                request, timeout=REQUEST_TIMEOUT_SECONDS
            ) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            msg = f"HTTP {error.code} from {path}: {detail}"
            raise ConversionError(msg) from error
        except (urllib.error.URLError, TimeoutError) as error:
            msg = f"cannot reach {self.base_url}{path}: {error}"
            raise ConversionError(msg) from error

    def convert(
        self, body: dict[str, Any], timeout: float, poll_interval: float
    ) -> dict[str, Any]:
        """変換タスクを登録し、完了まで待って結果を返す。"""
        # 同期APIはサーバー側の待ち時間上限で長い文書が打ち切られるため、非同期APIを使う。
        task = self.call("/v1/convert/source/async", body)
        task_id = task["task_id"]
        deadline = time.monotonic() + timeout
        while task.get("task_status") not in {"success", "failure"}:
            if time.monotonic() > deadline:
                msg = f"task {task_id} did not finish within {timeout:.0f} seconds"
                raise ConversionError(msg)
            time.sleep(poll_interval)
            task = self.call(f"/v1/status/poll/{task_id}")
        if task["task_status"] == "failure":
            reason = task.get("error_message") or task.get("task_meta")
            msg = f"task {task_id} failed: {reason}"
            raise ConversionError(msg)
        return self.call(f"/v1/result/{task_id}")


def venv_python(venv: Path) -> Path:
    """仮想環境のPythonのパスを返す。"""
    if os.name == "nt":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


def ensure_local_env(venv: Path = LOCAL_VENV) -> Path:
    """ローカル変換用の仮想環境を用意し、そのPythonのパスを返す。"""
    python = venv_python(venv)
    marker = venv / INSTALLED_MARKER
    packages = "\n".join([*TORCH_PACKAGES, *DOCLING_PACKAGES]) + "\n"
    if python.exists() and marker.exists() and marker.read_text("utf-8") == packages:
        return python
    print(f"installing docling into {venv}", file=sys.stderr)
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    pip = [str(python), "-m", "pip", "install", "--disable-pip-version-check"]
    subprocess.run([*pip, *TORCH_PACKAGES, "--index-url", TORCH_CPU_INDEX], check=True)
    subprocess.run([*pip, *DOCLING_PACKAGES], check=True)
    # 導入が途中で失敗した環境を完了済みと誤認しないよう、最後に記録する。
    marker.write_text(packages, encoding="utf-8")
    return python


def in_local_env() -> bool:
    """ローカル変換用の仮想環境で実行しているかを返す。"""
    return Path(sys.prefix).resolve() == LOCAL_VENV.resolve()


class LocalConverter:
    """docling-serveと同じオプションで、Doclingをこのプロセス内で実行する。"""

    def __init__(self, options: dict[str, Any]) -> None:
        # GPUがあってもCPUで推論する。Doclingは起動時にDOCLING_DEVICEを読む。
        os.environ["DOCLING_DEVICE"] = "cpu"
        from docling.datamodel.service.options import (
            ConvertDocumentsOptions,
        )
        from docling_core.types.doc import ImageRefMode
        from docling_jobkit.convert.manager import (
            DoclingConverterManager,
            DoclingConverterManagerConfig,
        )

        # docling-serveのオプションからPipelineの設定を作る処理は、docling-serveと同じjobkitに任せる。
        self.request = ConvertDocumentsOptions.model_validate(options)
        manager = DoclingConverterManager(
            DoclingConverterManagerConfig(
                enable_remote_services=True,
                allow_custom_picture_description_config=True,
            )
        )
        self.converter = manager.get_converter(
            manager.get_converter_options(self.request)
        )
        self.image_mode = ImageRefMode(self.request.image_export_mode.value)
        self.formats = {fmt.value for fmt in self.request.to_formats}

    def convert(self, source: str) -> dict[str, Any]:
        """1つの文書を変換し、docling-serveの結果と同じ形の辞書を返す。"""
        # Doclingは文書の不備を様々な例外で通知するため、1文書の失敗として扱い残りの変換を続ける。
        try:
            result = self.converter.convert(source, raises_on_error=False)
        except Exception as error:
            raise ConversionError(str(error)) from error
        document = result.document
        exports = {
            "md": (
                "md_content",
                lambda: document.export_to_markdown(
                    image_mode=self.image_mode,
                    page_break_placeholder=self.request.md_page_break_placeholder
                    or None,
                ),
            ),
            "json": ("json_content", document.export_to_dict),
            "html": (
                "html_content",
                lambda: document.export_to_html(image_mode=self.image_mode),
            ),
            "text": ("text_content", document.export_to_text),
            "doctags": ("doctags_content", document.export_to_doctags),
        }
        content = {
            field: export()
            for name, (field, export) in exports.items()
            if name in self.formats
        }
        return {
            "status": result.status.value,
            "document": content,
            "errors": [error.error_message for error in result.errors],
        }


def write_outputs(result: dict[str, Any], output_dir: Path, name: str) -> list[Path]:
    """結果の各形式をファイルに書き出し、書き出したパスを返す。"""
    if result.get("status") not in {"success", "partial_success"}:
        msg = f"status={result.get('status')} errors={result.get('errors')}"
        raise ConversionError(msg)
    document = result.get("document") or {}
    written: list[Path] = []
    for field, suffix in OUTPUTS.items():
        content = document.get(field)
        if not content:
            continue
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
        path = output_dir / f"{name}{suffix}"
        path.write_text(content, encoding="utf-8", newline="\n")
        written.append(path)
    if not written:
        msg = "the result contains no requested content"
        raise ConversionError(msg)
    return written


def parse_args() -> argparse.Namespace:
    """コマンドライン引数を解釈する。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="+", help="変換するファイルまたはURL")
    parser.add_argument(
        "--output-dir", "-o", type=Path, required=True, help="書き出すディレクトリ"
    )
    parser.add_argument(
        "--url",
        default=os.environ.get("DOCLING_SERVER_URL"),
        help="docling-serveのURL（既定: $DOCLING_SERVER_URL）。ない場合はローカルで変換する",
    )
    parser.add_argument(
        "--options",
        type=Path,
        help="変換オプションのJSON。${NAME}は環境変数で置き換える（既定: options.json）",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        help="1文書あたりの待ち時間の上限（秒）。既定はdocument_timeout+600",
    )
    parser.add_argument(
        "--poll-interval", type=float, default=5.0, help="状態確認の間隔（秒）"
    )
    args = parser.parse_args()

    missing = [s for s in args.sources if not is_url(s) and not Path(s).is_file()]
    if missing:
        parser.error(f"not found: {', '.join(missing)}")
    names = [stem(source) for source in args.sources]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        parser.error(f"inputs share an output name: {', '.join(duplicates)}")
    options_path = args.options or DEFAULT_OPTIONS
    try:
        args.options_data = expand(json.loads(options_path.read_text("utf-8")))
    except (OSError, json.JSONDecodeError, KeyError) as error:
        parser.error(f"cannot load options {options_path}: {error}")
    if not args.url and args.options is None:
        args.options_data.update(LOCAL_OCR)
    return args


def main() -> int:
    """各入力を順に変換し、1件でも失敗したら1を返す。"""
    args = parse_args()
    if not args.url and not in_local_env():
        # CPU版のtorchとDoclingを利用者の環境へ混ぜないよう、専用の仮想環境で実行し直す。
        python = ensure_local_env()
        return subprocess.run(
            [str(python), __file__, *sys.argv[1:]], check=False
        ).returncode
    options = args.options_data
    timeout = args.timeout or options.get("document_timeout", 3600) + (
        TIMEOUT_MARGIN_SECONDS
    )
    if args.url:
        client = Client(args.url, os.environ.get("DOCLING_API_KEY"))

        def convert(source: str) -> dict[str, Any]:
            return client.convert(
                request_body(source, options), timeout, args.poll_interval
            )

    else:
        convert = LocalConverter(options).convert
    args.output_dir.mkdir(parents=True, exist_ok=True)

    failures = 0
    total_started = time.perf_counter()
    for source in args.sources:
        started = time.perf_counter()
        try:
            result = convert(source)
            written = write_outputs(result, args.output_dir, stem(source))
        except ConversionError as error:
            failures += 1
            print(f"failed source={source} error={error}", file=sys.stderr)
            continue
        outputs = ",".join(str(path) for path in written)
        print(
            f"converted source={source} status={result['status']} "
            f"outputs={outputs} elapsed_seconds={time.perf_counter() - started:.3f}",
            file=sys.stderr,
        )
    print(
        f"docling2markdown converted={len(args.sources) - failures} "
        f"failed={failures} "
        f"elapsed_seconds={time.perf_counter() - total_started:.3f}",
        file=sys.stderr,
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
