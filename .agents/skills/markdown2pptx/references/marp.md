# Marp authoring rules

Rules for writing a Marp Markdown deck that converts cleanly to PPTX.

## Front matter

Start every deck with this front matter.

```markdown
---
marp: true
theme: default
paginate: true
lang: ja
size: 16:9
---
```

- `marp: true` is required. Marp CLI does not treat the file as a deck
  without it.
- `lang: ja` lets the browser pick Japanese fonts.
- Use the built-in `default`, `gaia`, or `uncover` theme. A custom theme
  needs `--theme-set <theme.css>` on every conversion.

## Slides

- Separate slides with a line that contains only `---`.
- Start each slide with one `#` or `##` heading as the slide title.
- Keep one message per slide. Use at most six bullets and avoid
  paragraphs longer than two lines. Marp shrinks only code blocks and
  headings marked with `<!-- fit -->`. Other text that overflows is cut off.
- In the `gaia` theme, `<!-- _class: lead -->` centers the title slide.
  The `default` and `uncover` themes have no `lead` class.
- Use `<!-- _paginate: false -->` to hide the page number on one slide.
- Put speaker notes in an HTML comment such as `<!-- Notes for the speaker -->`.
  Marp CLI writes them to the PPTX notes.

## Code and tables

- Code blocks are highlighted. Keep them to about 12 lines per slide.
- Tables are rendered, but more than five rows or columns become hard to read.
  Split them across slides.

## Images

- Set the width with `w:600` in the alt text. Place the image as a
  background on the right 40% with `bg right:40%` in the alt text.

  ```markdown
  ![w:600](https://example.com/image.png)
  ![bg right:40%](https://example.com/image.png)
  ```

- Local images need `--allow-local-files` on conversion. Keep the images next
  to the Markdown and use relative paths.

## Output format

- The default PPTX holds one image per slide. The text is not editable in
  PowerPoint.
- `--pptx-editable` keeps the text editable but is experimental and requires
  LibreOffice.
- Marp CLI reads Markdown from stdin when stdin is not a terminal and then
  waits for input. Always pass `--no-stdin` when running non-interactively.

## References

- [Marp CLI](https://github.com/marp-team/marp-cli)
- [Marpit Markdown](https://marpit.marp.app/markdown)
- [Marpit directives](https://marpit.marp.app/directives)
- [Image syntax](https://marpit.marp.app/image-syntax)
- [Marp Core](https://github.com/marp-team/marp-core)
