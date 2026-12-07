<!-- markdownlint-disable MD013 -->

# Conversion rules

`main.py` builds OneNote page XML (schema 2013) from Markdown.
`publish_onenote.ps1` registers the pages through the OneNote COM API and exports
the section.

## Processing flow

1. `main.py` converts each Markdown file into page XML and writes the XML files
   and `manifest.json` to a temporary directory.
2. `main.py` runs `publish_onenote.ps1` with Windows PowerShell 5.1.
3. `publish_onenote.ps1` opens or creates the notebook and the section with
   `OpenHierarchy`.
4. It deletes the existing pages, then adds each page with `CreateNewPage` and
   `UpdatePageContent`.
5. It deletes the existing output file and exports the section with `Publish`
   (format `0`, OneNote). `Publish` cannot overwrite a file.

## Element mapping

| Markdown | OneNote |
| --- | --- |
| Level-1 heading (`#`) | Page title. Only the last level-1 heading is used |
| Level-2 heading (`##`) | Paragraph with the built-in `h1` style |
| Level-3 heading (`###`) | Paragraph with the built-in `h2` style |
| Level-2 section whose heading contains `目次` | Removed. OneNote cannot follow the links, so readers use the page navigation |
| Paragraph and `>` quote | Paragraph. The `>` marker is removed |
| `-`, `*` and `1.` lists | Bullets for `-` and `*`. Numbered items keep the number as text |
| Top-level list | Nested one level under the preceding heading or paragraph, so the bullet does not stick out to the left of the heading |
| Code block or paragraph indented under a list item | Child of the list item. A blank line inside a list does not end the list |
| Table | OneNote table with borders. The header row is bold on `#DEEAF6` |
| Fenced code block | One-cell table on `#F2F2F2` in the code style |
| Fenced `mermaid` block | Numbered list titled `作業の流れ`. Nodes are listed in order of appearance, prefixed with the `subgraph` label |
| GFM alert (`> [!NOTE]` and others) | One-cell table filled with the color of the alert type. The body is converted with the same rules, so a code block becomes a nested table |
| Inline code | Code font on `#F2F2F2` |
| `**bold**` | Bold |
| `http` and `https` links | Hyperlinks |
| Relative and anchor links | Plain text. They do not resolve inside OneNote |
| HTML comment line (`<!--`) | Removed |

Other GFM syntax, such as images, footnotes, task lists, and nested quotes, is
not converted and appears as plain text.

## Styles

| Item | Value |
| --- | --- |
| Body, title, and headings | Yu Gothic |
| Code | Cascadia Code, 10 pt |
| Japanese text in code | BIZ UDGothic. Cascadia Code has no Japanese glyphs, and OneNote would fall back to MS Mincho |
| Page title | 20 pt |
| Body | 11 pt |
| `h1` | 16 pt, bold, `#1E4E79` |
| `h2` | 13 pt, bold, `#2E75B5` |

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
- [Basic writing and formatting syntax - Alerts - GitHub Docs](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#alerts)
