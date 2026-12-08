---
name: markdown2pptx
description: Use when creating a PowerPoint deck (.pptx) with Marp, either by converting an existing Marp Markdown file or by writing a Marp Markdown deck from given content first. Requires Node.js and Microsoft Edge or Google Chrome.
---

# Create a PPTX with Marp

Build a PowerPoint deck from Marp Markdown with Marp CLI 4.5.1. The source
Markdown is the master. The PPTX is generated from it and is not edited by
hand. Read [Marp authoring rules](references/marp.md) before writing or
changing a deck.

## Check prerequisites

Confirm the following before converting.

- `node --version` shows Node.js 18 or later.
- Microsoft Edge or Google Chrome is installed. Marp CLI renders the slides
  with the browser.
- The input is UTF-8 Markdown whose front matter has `marp: true`.
- The output path ends with `.pptx`. An existing file is replaced, so confirm
  with the user before overwriting a file they did not ask to regenerate.

If a condition is not met, do not convert. Report the missing condition.

## Write the deck

Skip this step when the user gives a finished Marp Markdown file.

1. Write the deck as one Markdown file next to the output, following
   [Marp authoring rules](references/marp.md).
2. Use only facts from the content the user gave. Mark missing information as
   `TBD` instead of inventing it.
3. Show the slide titles to the user when the content needed interpretation.

## Convert to PPTX

Run from the directory that contains the Markdown, so relative image paths
resolve.

<!-- markdownlint-disable MD013 -->

```powershell
# Convert the Marp Markdown into a PPTX (--no-stdin keeps Marp from waiting for input when stdin is not a terminal)
npx --yes @marp-team/marp-cli@4.5.1 '<input.md>' --no-stdin --pptx --output '<output.pptx>'
```

<!-- markdownlint-enable MD013 -->

- Add `--allow-local-files` only when the deck embeds local images. It lets
  the browser read local files, so use it only for trusted Markdown.
- Each slide becomes an image in the PPTX, so the text cannot be edited in
  PowerPoint. `--pptx-editable` produces editable slides but is experimental
  and requires LibreOffice. Use it only when the user asks for editable slides.

## Verify and report

1. Confirm that the command exits with code 0 and prints
   `<input.md> => <output.pptx>`.
2. Confirm that the PPTX exists and is not empty.
3. Render the slides as PNG files to a temporary directory and inspect them
   for overflowing text, missing glyphs, and broken images.

   <!-- markdownlint-disable MD013 -->

   ```powershell
   # Render each slide as a PNG file to check the layout
   npx --yes @marp-team/marp-cli@4.5.1 '<input.md>' --no-stdin --images png --output "$env:TEMP\marp-check\slide.png"
   ```

   <!-- markdownlint-enable MD013 -->

4. If a slide overflows, split the slide or shorten the text, then convert
   again.

Return the absolute paths of the Markdown and the PPTX. On failure, report the
step that failed and the Marp CLI message. Keep the Markdown.
