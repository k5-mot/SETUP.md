<!-- markdownlint-disable MD013 -->

# Template rules

Pandoc reads the slide masters, slide layouts, theme colors, and fonts of the
reference PPTX given with `--reference-doc`. It ignores the slides in it, so a
template may keep example slides.

## Default template

[template.pptx](template.pptx) is the reference PPTX of Pandoc
(`pandoc -o template.pptx --print-default-data-file reference.pptx`) with one
change: in the slide master theme (`ppt/theme/theme1.xml`), the East Asian
font (`<a:ea>`) and the Japanese font (`<a:font script="Jpan">`) of the major
and minor fonts are `Yu Gothic` instead of an empty value and MS PGothic. The
slide size is 16:9.

## Layout names

Pandoc finds layouts by their English names. A layout that is missing falls
back to the layout of the Pandoc default template, which ignores the design of
the user's template.

| Layout | Used for |
| --- | --- |
| `Title Slide` | The title slide from the metadata |
| `Section Header` | `#` headings |
| `Title and Content` | Most slides |
| `Two Content` | Two columns |
| `Comparison` | Two columns where a column has text followed by an image or a table |
| `Content with Caption` | Text followed by an image or a table |
| `Blank` | Slides with only speaker notes |

`main.py` lists the layout names of a template and exits with code 1 when one
of these names is missing.

## Use a template made in Japanese PowerPoint

PowerPoint in Japanese names the built-in layouts in Japanese, for example
`タイトル スライド` and `タイトルとコンテンツ`. Rename them before using the
template.

1. Open the template in PowerPoint and select View > Slide Master.
2. Right-click each layout, select Rename Layout, and enter the English name
   from the table above.
3. Save the file and run `main.py` on it again.

Keep the placeholders of each layout. Pandoc puts the title into the title
placeholder and the body into the content placeholders. `Two Content` and
`Comparison` need two content placeholders.

## References

- [Pandoc User's Guide: Options affecting specific writers, --reference-doc](https://pandoc.org/MANUAL.html#option--reference-doc)
