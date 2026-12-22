<!-- markdownlint-disable MD013 -->

# Conversion rules

`main.py` copies the section files, and `export_onenote.ps1` reads every page
as OneNote page XML (schema 2013) through the OneNote COM API. `main.py` then
converts the page XML into GitHub Flavored Markdown.

## Processing flow

1. `main.py` copies each input into a temporary folder as `<NNN>-<name>.one`.
   OneNote writes to a section file it opens, so the inputs stay unchanged.
   The number keeps the input order.
2. `main.py` runs `export_onenote.ps1` with Windows PowerShell 5.1.
3. `export_onenote.ps1` opens the folder as a notebook with `OpenHierarchy`.
   A `.one` file opened directly becomes an open section, which the COM API
   can neither close nor remove from the list.
4. It opens each section, calls `SyncHierarchy`, and waits until the section
   no longer reports `areAllPagesAvailable="false"`. Right after opening, the
   page list is empty. While a section is loading, OneNote returns
   `hrNotYetSynchronized` (`0x8004201D`), and the script retries.
5. It writes each page with `GetPageContent` and `piBinaryData`, so the XML
   contains the image data, and writes `manifest.json`.
6. It closes the notebook with `CloseNotebook`.
7. `main.py` converts each page XML into Markdown and writes the images.

## Element mapping

The mapping is the reverse of [markdown2onenote](../../markdown2onenote/references/conversion.md),
so a page created by markdown2onenote becomes Markdown close to its source.

### Blocks

| OneNote | Markdown |
| --- | --- |
| Page title | Level-1 heading |
| Paragraph with the built-in `h1` to `h6` style | Level-2 to level-6 headings (`h5` and `h6` both become level 6). Bold on the heading text is dropped |
| Paragraph | Paragraph. Text that would start a Markdown block (`#`, `>`, `-`, `1.`) is escaped |
| Paragraph with the `code` style | Fenced code block. Consecutive code paragraphs form one block |
| Gray line of `─` (10 or more) | Thematic break (`---`) |
| Bullet | Bullet item with `-` |
| Numbering | Item with the number OneNote shows (the `text` attribute), so start numbers and sequences are kept |
| Bullet starting with `☐` or `☒`, or a to-do tag | Task list item |
| Children of a list item | Indented by the marker width as part of the item |
| Children of a heading or paragraph | Placed after the parent at the same level |
| One-cell table on `#F2F2F2`, or with only `code` paragraphs | Fenced code block. The language is unknown |
| One-cell table with an alert fill | GFM alert. The first line with the alert label is dropped |
| Other one-cell table | Block quote |
| Table | GFM table. The first row is the header, and bold on header cells is dropped. Alignment comes from the header cells. Paragraphs in a cell are joined with `<br>` |
| Image | Image file in `images/`, referenced with a relative path and the alt text |
| Attached file or media | `［添付ファイル: <name>］` text |

Alert fills follow markdown2onenote: `#DDF4FF` NOTE, `#DAFBE1` TIP,
`#FBEFFF` IMPORTANT, `#FFF8C5` WARNING, `#FFEBE9` CAUTION.

### Inline

| OneNote | Markdown |
| --- | --- |
| `font-weight:bold` | `**bold**` |
| `font-style:italic` | `*italic*` |
| `line-through` | `~~strike~~` |
| `text-decoration:underline` | `<ins>` |
| `vertical-align:super`, `sub` | `<sup>`, `<sub>` |
| `background:yellow` | `<mark>` |
| Code fonts (Cascadia Code, Consolas, Courier, BIZ UDGothic, MS Gothic) or `#F2F2F2` background | Inline code |
| Hyperlink | Inline link with the URL |
| Line break | `<br>` |

Markers open and close only where the style changes, so bold that contains
inline code stays one bold span. Spaces at the edge of a styled run are moved
outside the markers. OneNote wraps lines inside HTML attributes, so styles are
read after removing all whitespace.

## Known limitations

- Information that markdown2onenote does not store cannot come back: the
  table of contents, relative and anchor links, the language of code blocks,
  Mermaid diagrams (they stay as numbered lists), image alt text, and soft
  line breaks (lines of one paragraph are joined).
- `h1` holds both level-1 and level-2 headings of the source, so both become
  level 2.
- Ink, handwriting, audio, and the layout position of outlines are not
  converted. Outlines are read in XML order.
- Subpage levels are ignored. Every page is written at the same level.
- The script needs the OneNote desktop app on Windows. Only the XML conversion
  runs in CI.

## References

- [OneNote 2013 developer reference](https://learn.microsoft.com/en-us/office/client-developer/onenote/onenote-home)
- [Application interface (OneNote)](https://learn.microsoft.com/en-us/office/client-developer/onenote/application-interface-onenote)
- [GitHub Flavored Markdown Spec](https://github.github.com/gfm/)
