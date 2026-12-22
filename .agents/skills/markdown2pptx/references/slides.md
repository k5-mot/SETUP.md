<!-- markdownlint-disable MD013 -->

# Slide authoring rules

Rules for writing a Markdown deck that Pandoc converts cleanly into a PPTX with
`--slide-level=2`. [The sample deck](../tests/sample.md) uses every rule below.

## Metadata and title slide

Start every deck with this metadata block. Pandoc builds the first slide from
it with the `Title Slide` layout.

```markdown
---
title: Deck title
subtitle: Optional subtitle
author: Presenter or team
date: 2026-12-22
lang: ja-JP
---
```

- `lang: ja-JP` marks the text as Japanese, so PowerPoint uses the East Asian
  font of the template and checks Japanese spelling.
- Without `title`, the deck starts with the first content slide.

## Slides and layouts

Pandoc picks the layout from the slide content.

| Markdown | Layout |
| --- | --- |
| Metadata block | `Title Slide` |
| `#` heading with no other content | `Section Header` |
| `##` heading with text, lists, a table, code, or one image | `Title and Content` |
| `##` heading with a `columns` div of two `column` divs | `Two Content` |
| Two columns where a column has text followed by an image or a table | `Comparison` |
| One column of text followed by an image or a table | `Content with Caption` |
| A slide with only speaker notes | `Blank` |

- Start each slide with a `##` heading as the slide title. Use `#` only for
  section header slides.
- Do not put content directly under a `#` heading. Pandoc would place it on a
  separate slide without a title.
- `---` on its own line starts a new slide without a title. Avoid it, because
  every slide should have a title.
- Keep one message per slide. Use at most six bullets of one line each. Text
  that does not fit overflows the placeholder, because Pandoc does not shrink
  it.

## Columns

```markdown
:::::: columns
::: column
Left column.
:::
::: column
- Right column
:::
::::::
```

## Speaker notes

Put speaker notes in a `notes` div. Pandoc writes them to the notes page.

```markdown
::: notes
Notes for the speaker.
:::
```

## Tables, code, and images

- Tables become PowerPoint tables. Column alignment is kept. More than five
  rows or columns become hard to read, so split them across slides.
- Code blocks use a monospace font without line wrapping. Keep them to about
  12 lines of at most 60 characters.
- Images use a path relative to the Markdown. Put one image on a slide with
  only the title, so Pandoc scales it to the content area. The alt text
  becomes the caption.

## Unsupported syntax

- HTML, Marp directives, and CSS are ignored. Style the deck in the template.
- GitHub alerts (`> [!NOTE]`) become plain quotes. Mermaid blocks stay code.
  Render diagrams to an image first.

## References

- [Pandoc User's Guide: Slide shows](https://pandoc.org/MANUAL.html#slide-shows)
- [Pandoc User's Guide: Structuring the slide show](https://pandoc.org/MANUAL.html#structuring-the-slide-show)
- [Pandoc User's Guide: Speaker notes](https://pandoc.org/MANUAL.html#speaker-notes)
