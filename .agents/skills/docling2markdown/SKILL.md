---
name: docling2markdown
description: Use when converting PDF, DOCX, PPTX, XLSX, HTML, or image files (local paths or URLs) into Markdown and Docling JSON through a docling-serve server, or through a local CPU-only Docling install when no server is configured, with OCR for Japanese and English, table structure, code and formula enrichment, and AI picture descriptions. Do not use for converting Markdown into other formats.
---

# Convert documents to Markdown with Docling

Send each document to docling-serve, wait for the asynchronous conversion, and
write `<name>.md` and `<name>.json` into the output directory. When neither
`--url` nor `DOCLING_SERVER_URL` is set, convert locally with Docling instead.
The conversion options are in [options.json](options.json) for both modes.

## Check inputs

Confirm the following before running the script.

- Server mode: docling-serve is reachable. `curl <url>/health` returns
  `{"status":"ok"}`. The URL comes from `--url`, then `DOCLING_SERVER_URL`.
  `DOCLING_API_KEY` is set when the server requires an API key.
- Local mode (no URL): the user agrees to the first-run install described in
  [Local conversion](#local-conversion), which downloads several GB.
- Every `${NAME}` placeholder in the options file has an environment variable.
  The default options need `OPENAI_BASE_URL`, `OPENAI_API_KEY`, and
  `OPENAI_MODEL` for picture descriptions. The script does not read `.env`;
  load it into the environment before running.
- The user agrees with the output directory. Existing files with the same
  name are replaced.
- The documents may be sent to the server. Both modes forward pictures to the
  configured LLM endpoint.

If a condition is not met, do not run the script. Report the missing condition.

## Convert

<!-- markdownlint-disable MD013 -->

```powershell
# Convert local files and URLs into Markdown and JSON in the output directory
python .agents/skills/docling2markdown/main.py '<file.pdf>' '<https://example.com/doc.pdf>' --output-dir '<output directory>'
```

<!-- markdownlint-enable MD013 -->

- Sources: local files or `http(s)` URLs. Each source is converted on its own.
  Two sources with the same file name stem are rejected.
- `--output-dir`: directory to write. Required.
- `--url`: docling-serve base URL. Without it and without
  `DOCLING_SERVER_URL`, the conversion runs locally.
- `--options`: options JSON sent as `options`. Defaults to
  [options.json](options.json). Copy it to change OCR languages, formats, or
  the picture description model.
- `--timeout`: seconds to wait for one document. Defaults to
  `document_timeout` plus 600 seconds.
- `--poll-interval`: seconds between status checks. Defaults to 5.

The output names follow `to_formats`: `md` → `.md`, `json` → `.json`,
`html` → `.html`, `text` → `.txt`, `doctags` → `.doctags`.

## Local conversion

Without a server URL, the script runs itself again inside a dedicated virtual
environment at `~/.cache/docling2markdown/venv`, so the packages do not mix
with the user's Python.

- The first run creates the environment with the current Python and installs
  the pinned packages: `torch` and `torchvision` from the PyTorch CPU index
  first, then `docling`, `docling-jobkit`, and `easyocr` from PyPI. Installing
  torch first keeps pip from pulling the CUDA build on Linux. Later runs reuse
  the environment while the pinned versions are unchanged.
- Inference runs on the CPU (`DOCLING_DEVICE=cpu`), even when a GPU exists.
- `docling-jobkit` turns the options into the Docling pipeline in the same way
  as docling-serve, so the same options file works in both modes.
- With the default options file, the local mode replaces the OCR settings with
  `"ocr_preset": "easyocr"` and `"ocr_lang": ["ja", "en"]`, because Tesseract
  needs a separate install. A file given with `--options` is used as is.
- Docling downloads its models from Hugging Face on the first conversion.
- To reinstall, delete the environment directory and run again.

## Server requirements

The default options need these docling-serve settings.

- `DOCLING_SERVE_ALLOW_CUSTOM_PICTURE_DESCRIPTION_CONFIG=true` for
  `picture_description_custom_config`.
- `DOCLING_SERVE_ENABLE_REMOTE_SERVICES=true` for the API picture description
  engine.
- Tesseract with the `jpn`, `jpn_vert`, and `eng` language data.
- `OPENAI_BASE_URL` must be reachable from the docling-serve server, not
  only from this machine. The script appends `/v1/chat/completions`.

To convert without picture descriptions, use an options file with
`"do_picture_description": false` and without
`picture_description_custom_config`.

## Verify and report

Confirm that the command exits with code 0 and that the last log line reports
`failed=0`. Exit code 1 means at least one source failed; each failure has a
`failed source=... error=...` line. Exit code 2 means invalid arguments or
options, and nothing was sent. Return the absolute paths of the written files
and any failed sources with their errors.

## References

- [docling-serve usage](https://github.com/docling-project/docling-serve/blob/main/docs/usage.md)
