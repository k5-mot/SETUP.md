---
name: markdown2pptx
description: Use when creating a PowerPoint deck (.pptx) from Markdown with Pandoc and a PowerPoint template, either by converting an existing Markdown deck or by writing one from given content first. The slides use the layouts of the template and stay editable. Requires Pandoc.
---

# Create a PPTX from a template

Build a PowerPoint deck from Markdown with Pandoc 3.11 or later. Pandoc takes
the slide masters, layouts, theme, and fonts from a reference PPTX, so the deck
follows the template and its text stays editable. The Markdown is the master.
The PPTX is generated from it and is not edited by hand. Read
[Slide authoring rules](references/slides.md) before writing or changing a
deck, and [Template rules](references/template.md) before using or changing a
template.

## Check prerequisites

Confirm the following before converting.

- `pandoc --version` shows Pandoc 3.11 or later.
- The input is UTF-8 Markdown.
- The template is [the default template](references/template.pptx) or a
  `.pptx` or `.potx` the user gave. For a template the user gave, run the
  check below and confirm that it exits with code 0.
- The output path ends with `.pptx`. An existing file is replaced, so confirm
  with the user before overwriting a file they did not ask to regenerate.

<!-- markdownlint-disable MD013 -->

```powershell
# List the slide layouts of the template and fail when a layout that Pandoc uses is missing
python .agents/skills/markdown2pptx/main.py '<template.pptx>'
```

<!-- markdownlint-enable MD013 -->

If a condition is not met, do not convert. Report the missing condition. For a
missing layout, report the `missing layout name=` lines and the fix in
[Template rules](references/template.md).

## Write the deck

Skip this step when the user gives a finished Markdown deck.

1. Write the deck as one Markdown file next to the output, following
   [Slide authoring rules](references/slides.md).
2. Use only facts from the content the user gave. Mark missing information as
   `TBD` instead of inventing it.
3. Show the slide titles to the user when the content needed interpretation.

## Convert to PPTX

Run from the directory that contains the Markdown, so relative image paths
resolve.

<!-- markdownlint-disable MD013 -->

```powershell
# Convert the Markdown into a PPTX that uses the layouts of the template
pandoc '<input.md>' --to=pptx --slide-level=2 --reference-doc='<template.pptx>' --output='<output.pptx>'
```

<!-- markdownlint-enable MD013 -->

- `--slide-level=2` makes each `##` heading a slide and each `#` heading a
  section header slide. Keep it, because the authoring rules assume it.
- Use the absolute path of [the default template](references/template.pptx)
  when the user gives no template.

## Verify and report

1. Confirm that Pandoc exits with code 0 and that the PPTX exists and is not
   empty.
2. Render the slides as PNG files to a temporary directory and inspect them
   for overflowing text, missing glyphs, broken images, and slides that did
   not get the expected layout. On Windows with PowerPoint, run the command
   below in Windows PowerShell. Elsewhere, convert with LibreOffice
   (`soffice --headless --convert-to pdf`) and inspect the PDF.

   <!-- markdownlint-disable MD013 -->

   ```powershell
   # Export each slide of the PPTX as a PNG file with PowerPoint
   $PowerPoint = New-Object -ComObject PowerPoint.Application
   $Deck = $PowerPoint.Presentations.Open('<absolute output.pptx>', $true, $false, $false)
   $Deck.Export("$env:TEMP\pptx-check", 'PNG', 1280, 720)
   $Deck.Close(); $PowerPoint.Quit()
   ```

   <!-- markdownlint-enable MD013 -->

3. If a slide overflows, split the slide or shorten the text, then convert
   again. Pandoc does not shrink text to fit.

Return the absolute paths of the Markdown and the PPTX. On failure, report the
step that failed and the Pandoc message. Keep the Markdown.
