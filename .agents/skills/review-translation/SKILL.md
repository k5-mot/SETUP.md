---
name: review-translation
description: Use when reviewing a Japanese translation PDF against its English source PDF. Converts both PDFs with docling2markdown, splits them into numbered segments, aligns and reviews the segments, and writes a Japanese report of mistranslations, omissions, number errors, and suggested fixes. Does not edit or retranslate the documents.
---

# Review a Japanese translation against the English source

Compare an English source PDF with its Japanese translation PDF and list the
places where the translation needs a fix. The result is a report with the
location, the source text, the current translation, the issue, and a
suggested fix. Do not change the documents and do not translate the whole
document.

Read [Review rules](references/review-rules.md) before reviewing and
[Review format](references/review-format.md) before writing `review.json`.

## Check inputs

Confirm the following before converting.

- The source is an English PDF and the translation is its Japanese PDF.
- The prerequisites of [docling2markdown](../docling2markdown/SKILL.md) are
  met, in server mode or in local mode.
- The user agrees with the output directory. Files with the same name are
  replaced.
- The documents may be processed by the docling2markdown backend and by this
  agent. Do not send them anywhere else.
- When the user gives a glossary, it is a CSV with the columns
  `english-short,english-long,japanese-short,japanese-long,kind,description,note,reference`.

If a condition is not met, do not convert. Report the missing condition.

## Convert both PDFs

Convert the two PDFs into separate directories, because they may share a file
name.

<!-- markdownlint-disable MD013 -->

```powershell
# Convert the English source and the Japanese translation into Markdown and Docling JSON
python .agents/skills/docling2markdown/main.py '<source.pdf>' --output-dir '<output>/source'
python .agents/skills/docling2markdown/main.py '<translation.pdf>' --output-dir '<output>/translation'
```

<!-- markdownlint-enable MD013 -->

Pictures are not reviewed. When the user does not need picture descriptions,
pass an options file without picture description, as docling2markdown
describes.

## Split into segments

<!-- markdownlint-disable MD013 -->

```powershell
# Number the paragraphs, headings, list items, and table rows of both documents in reading order
python .agents/skills/review-translation/main.py segments '<output>/source/<source>.json' '<output>/translation/<translation>.json' --output-dir '<output>'
```

<!-- markdownlint-enable MD013 -->

The command writes `segments.json` and `segments.md`. In `segments.md`, each
line is `- <id> [p.<page> <kind>] <text>`, grouped by section. Source IDs
start with `S` and translation IDs with `T`. Segments marked
`translator_note` start with `コラム：`, `訳注：`, `訳者注：`, or `補足：`. They
are notes added by the translator and are left out of the review.

## Review

1. Read `segments.md` section by section. For a long document, keep one
   section of the source and the matching part of the translation in view at
   a time, and write the results for that section before moving on.
2. Align every source segment with the translation segments that express the
   same content, following [Review rules](references/review-rules.md). One
   group may hold several segments on either side when a paragraph is split or
   merged.
3. Assess each group and write the verdict, findings, and suggested fixes.
4. Record source segments without a translation in `source_only` and
   translation segments without a source in `translation_only`.
5. Write `<output>/review.json` in the [Review format](references/review-format.md).

Use only the text in the segments and the glossary. Do not guess content that
the segments do not show. When the PDF extraction looks broken, for example
with garbled characters, say so in the finding instead of judging the
translation.

## Write the report

<!-- markdownlint-disable MD013 -->

```powershell
# Check that every segment is reviewed exactly once, then write the Japanese report
python .agents/skills/review-translation/main.py report '<output>/segments.json' '<output>/review.json' --output '<output>/review.md'
```

<!-- markdownlint-enable MD013 -->

Exit code 1 lists the problems as `invalid ...` lines, such as unknown IDs,
segments that are not reviewed, or IDs used twice. Fix `review.json` and run
the command again until it exits with code 0.

## Verify and report

Confirm that the report command exits with code 0 and prints `errors=0`.
Reread the `error` findings against `segments.md` and confirm that each one
quotes the right segments. Return the absolute path of `review.md`, the number
of findings by severity, and the most important findings in a few lines.
