---
name: onenote2markdown
description: Use when converting OneNote section files (.one) into GitHub Flavored Markdown on Windows with OneNote desktop installed. Each page becomes one Markdown file, and embedded images are saved next to it. Do not use for converting Markdown into OneNote; use markdown2onenote for that.
---

# Convert OneNote to Markdown

Convert one or more OneNote section files (`.one`) into GitHub Flavored
Markdown (GFM). Each page becomes one Markdown file in page order. Read
[Conversion rules](references/conversion.md) before changing the output or
investigating a conversion problem.

## Check prerequisites

Confirm the following before running the conversion.

- The OS is Windows and OneNote desktop (Microsoft 365 or OneNote 2016) is
  installed. OneNote for Windows 10 has no COM API.
- `powershell.exe` (Windows PowerShell 5.1) is available. The OneNote COM API
  fails under PowerShell 7, so the script always calls Windows PowerShell 5.1.
- Every input is a `.one` section file, and no two inputs share a file name.
  Notebook folders and `.onepkg` packages are not accepted.
- The user agrees with the output directory. Files with the same name are
  replaced. Other files are kept.

If a condition is not met, do not run the script. Report the missing condition.

## Convert

Run from the repository root.

<!-- markdownlint-disable MD013 -->

```powershell
# Write each page of the sections as one Markdown file under the output directory
python .agents/skills/onenote2markdown/main.py '<first.one>' '<second.one>' --output-dir '<output directory>'
```

<!-- markdownlint-enable MD013 -->

- The script copies the inputs to a temporary folder and opens the copy as a
  notebook, because OneNote updates a section file that it opens. The inputs
  are not changed. The temporary notebook is closed afterwards.
- Output layout: `<output directory>/<section>/<NN>-<page title>.md`, with
  images in `<output directory>/<section>/images/<NN>-<MM>.<ext>`.

## Verify and report

Confirm that the command exits with code 0, the last log line reports the
expected `pages=` count, and each Markdown file starts with the page title as a
level-1 heading.

After changing `main.py`, run `python tests/test_onenote2markdown.py`. Then
convert [the markdown2onenote GFM sample](../markdown2onenote/tests/sample.md)
into a scratch notebook with markdown2onenote, convert the `.one` file back,
and compare the result with the sample. Differences listed under Known
limitations in [Conversion rules](references/conversion.md) are expected.
Close and delete the scratch notebook afterwards.

Return the absolute paths of the written Markdown files. On failure, report the
step that failed and the error message.
