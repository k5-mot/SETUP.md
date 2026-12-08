---
name: markdown2onenote
description: Use when converting GitHub Flavored Markdown documents into OneNote pages and exporting them as a OneNote section file (.one) on Windows with OneNote desktop installed. One Markdown file becomes one page. Do not use for writing the document body.
---

# Convert Markdown to OneNote

Convert one or more GitHub Flavored Markdown (GFM) files into OneNote pages and
export the section as a `.one` file. Each Markdown file becomes one page in the
given order. Read [Conversion rules](references/conversion.md) before changing
the output style or investigating a rendering problem.

## Check prerequisites

Confirm the following before running the conversion.

- The OS is Windows and OneNote desktop (Microsoft 365 or OneNote 2016) is
  installed. OneNote for Windows 10 has no COM API.
- `powershell.exe` (Windows PowerShell 5.1) is available. The OneNote COM API
  fails under PowerShell 7, so the script always calls Windows PowerShell 5.1.
- `pandoc` is on `PATH` and `pandoc --list-extensions=gfm` lists `+alerts`.
  The script parses GFM with Pandoc.
- Every input exists, is UTF-8 Markdown, and has a level-1 heading (`#`) or a
  front matter `title` for the page title. Local images are read relative to
  the Markdown file.
- The user agrees that the target section is overwritten. The script deletes
  the section permanently, then creates it and its pages again.

If a condition is not met, do not run the script. Report the missing condition.

## Convert and export

Run from the repository root. Pass the Markdown files in page order.

<!-- markdownlint-disable MD013 -->

```powershell
# Convert each Markdown file into one page, then export the section as a .one file
python .agents/skills/markdown2onenote/main.py '<first.md>' '<second.md>' --notebook '<notebook-name>' --section '<section-name>' --output '<output.one>'
```

<!-- markdownlint-enable MD013 -->

- `--notebook`: notebook name. The notebook is opened or created in the OneNote
  default local notebook folder.
- `--section`: section name. Defaults to the base name of `--output`.
- `--output`: `.one` file to write. An existing file is replaced.

## Verify and report

Confirm that the command exits with code 0, the log line reports the expected
`pages=` count, and the `.one` file exists and is not empty.

When the layout matters, export a page to PDF and inspect it. Use the OneNote COM
`Publish` method with format `3` (PDF) on the page ID from `GetHierarchy`.

After changing `main.py`, convert [the GFM sample](tests/sample.md) into a
scratch notebook, export it to PDF, and check that every section shows its
syntax as described in [Conversion rules](references/conversion.md). Close and
delete the scratch notebook afterwards.

Return the absolute path of the `.one` file. On failure, report the step that
failed and the error message. Keep the input Markdown unchanged.
