<!-- markdownlint-disable MD013 -->

# Conversion rules

`main.py` parses GitHub Flavored Markdown with Pandoc (`pandoc --from gfm --to json`)
and builds OneNote page XML (schema 2013) from the syntax tree.
`publish_onenote.ps1` registers the pages through the OneNote COM API and exports
the section.

## Processing flow

1. `main.py` parses each Markdown file with Pandoc, converts the syntax tree into
   page XML, and writes the XML files and `manifest.json` to a temporary directory.
2. `main.py` runs `publish_onenote.ps1` with Windows PowerShell 5.1.
3. `publish_onenote.ps1` opens or creates the notebook with `OpenHierarchy`.
4. It opens the section, deletes it permanently, and creates it again.
   Deleting only the pages keeps their history in the section file, which
   grows with every run. Right after a notebook opens, its section list is
   empty, so the script opens the section by name instead of searching the
   list. While a section is still loading, OneNote returns
   `hrNotYetSynchronized` (`0x8004201D`), and the script retries.
5. It adds each page with `CreateNewPage` and `UpdatePageContent`.
6. It saves the section with `SyncHierarchy`, waits until the section file in
   the notebook folder has stopped changing for two seconds, and copies it to
   the output file. The
   section file of a local notebook is already a `.one` file. `Publish` with
   format `0` is not used, because it can crash OneNote while the same export
   from the OneNote menu still works.

## Element mapping

[The GFM sample](../tests/sample.md) contains every element below.

### Blocks

| Markdown | OneNote |
| --- | --- |
| First level-1 heading | Page title. Without one, the front matter `title` is used |
| Other level-1 and level-2 headings | Paragraph with the built-in `h1` style |
| Level-3 to level-6 headings | Paragraphs with the built-in `h2` to `h5` styles |
| Section whose heading contains `目次` | Removed up to the next heading of the same or higher level. OneNote cannot follow the links, so readers use the page navigation |
| Paragraph | Paragraph. Lines joined by a soft break become one paragraph. Japanese lines are joined without a space |
| Hard line break (two spaces, `\` or `<br>`) | New paragraph |
| Thematic break (`***`, `---`, `___`) | Gray line of box-drawing characters |
| Bullet list (`-`, `*`, `+`) | Bullets |
| Ordered list (`1.`, `1)`) | OneNote numbering in the `1.` or `1)` format. The first item sets `restartNumberingAt`, so each list starts from its own first number |
| Task list item | Bullet with `☐` or `☒` |
| List | Nested one level under the preceding heading or paragraph, so the bullet does not stick out to the left of the heading. After a table or a code block, an empty paragraph is the parent |
| Second and later blocks in a list item | Children of the list item |
| Block quote | One-cell table on `#F6F8FA`. Nested quotes become nested tables |
| GFM alert (`> [!NOTE]` and others) | One-cell table filled with the color of the alert type. The body is converted with the same rules |
| Fenced and indented code block | One-cell table on `#F2F2F2` in the code style |
| Fenced `mermaid` block | List with OneNote numbering titled `作業の流れ`. Nodes are listed in order of appearance, prefixed with the `subgraph` label |
| Display math (`$$` and fenced `math`) | Code block with the TeX source. OneNote cannot render TeX |
| Table | OneNote table with borders. The header row is bold on `#DEEAF6`. Column alignment is kept. Column widths follow the text length |
| Local PNG, JPEG, or GIF image | Embedded image, scaled to at most 560 pt wide. OneNote cannot mix text and images in one paragraph, so an image inside text is shown as `［alt text］` in the text and placed after the paragraph |
| Remote or other image | Link or text with the alt text |
| HTML block | Tags removed and the text kept. `<summary>` becomes a bold line starting with `▼`. `align="center"` and `align="right"` set the paragraph alignment |
| HTML comment | Removed |
| Footnote definition | Listed under a `脚注` heading at the end of the page |

### Inline

| Markdown | OneNote |
| --- | --- |
| `*italic*` and `_italic_` | Italic |
| `**bold**` and `__bold__` | Bold |
| `~~strike~~` and `~strike~` | Strikethrough. Pandoc does not parse the single-tilde form, so the converter handles it |
| Inline code and inline math | Code font on `#F2F2F2` |
| `http`, `https`, and `mailto` links, including autolinks and reference links | Hyperlinks |
| Relative and anchor links | Plain text. They do not resolve inside OneNote |
| `<kbd>`, `<code>` | Code font on `#F2F2F2` |
| `<sub>`, `<sup>` | Subscript, superscript |
| `<ins>`, `<u>` | Underline |
| `<mark>` | Yellow highlight |
| `<b>`, `<strong>`, `<i>`, `<em>`, `<s>`, `<del>` | Bold, italic, or strikethrough |
| Tags that GFM filters (`<script>` and others) | Shown as text |
| Other HTML tags | Removed |
| Footnote reference | Superscript `[n]` |
| Emoji and emoji shortcodes | Emoji in Segoe UI Emoji |
| Backslash escapes and character references | The character itself |

## Styles

| Item | Value |
| --- | --- |
| Body, title, and headings | Yu Gothic |
| List numbers | Yu Gothic, 11 pt. Without a font, OneNote shows the numbers in Verdana |
| Code | Cascadia Code, 10 pt |
| Japanese text in code | BIZ UDGothic. Cascadia Code has no Japanese glyphs, and OneNote would fall back to MS Mincho |
| Emoji | Segoe UI Emoji, not bold. Bold emoji appear as boxes in PDF output |
| Page title | 20 pt |
| Body | 11 pt |
| `h1` | 16 pt, bold, `#1E4E79` |
| `h2` | 13 pt, bold, `#2E75B5` |
| `h3` | 12 pt, bold, `#1E4E79` |
| `h4` | 11 pt, bold, `#2E75B5` |
| `h5` | 11 pt, bold italic, `#595959` |

Heading styles do not set bold. The converter makes the heading text bold
instead, so that emoji in the heading stay regular weight.

Alert label color and fill follow the GitHub colors. Labels are text only,
because emoji render as boxes in OneNote and in PDF output.

| Alert | Label | Label color | Fill |
| --- | --- | --- | --- |
| `NOTE` | Note | `#0969DA` | `#DDF4FF` |
| `TIP` | Tip | `#1A7F37` | `#DAFBE1` |
| `IMPORTANT` | Important | `#8250DF` | `#FBEFFF` |
| `WARNING` | Warning | `#9A6700` | `#FFF8C5` |
| `CAUTION` | Caution | `#CF222E` | `#FFEBE9` |

## Known limitations

- `<details>` cannot fold in OneNote. The body is always shown.
- Mentions (`@user`), issue references (`#1`), and commit hashes stay plain
  text. They need a GitHub repository to resolve.
- Extended autolinks need a space or the start of a line before them, as the
  GFM specification says. A URL right after `：` is not linked.
- In PDF output, emoji in the page title appear as boxes. OneNote stores
  them correctly.
- Code indentation is passed as plain spaces. OneNote keeps them, while
  `&nbsp;` makes indented lines taller and adds non-space characters to
  copied code.
- Setting `Indents` on the outline does not align bullets reliably, so the
  converter nests lists instead.
- The script needs the OneNote desktop app on Windows. It cannot run in CI.

## References

- [OneNote 2013 developer reference](https://learn.microsoft.com/en-us/office/client-developer/onenote/onenote-home)
- [Application interface (OneNote)](https://learn.microsoft.com/en-us/office/client-developer/onenote/application-interface-onenote)
- [OneNote XML schema reference](https://learn.microsoft.com/en-us/office/client-developer/onenote/onenote-developer-reference)
- [GitHub Flavored Markdown Spec](https://github.github.com/gfm/)
- [Pandoc User's Guide](https://pandoc.org/MANUAL.html)
- [Basic writing and formatting syntax - Alerts - GitHub Docs](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#alerts)
