# 📓 onenote2markdown

OneNoteのセクションファイル（`.one`）の各ページを、GitHub Flavored Markdown（GFM）に変換するツールである。
1ページが1つのMarkdownファイルになり、ページ内の画像は別ファイルとして書き出す。
[markdown2onenote](../markdown2onenote/README.md)の逆変換にあたる。
本書は、Agent Skillとしてではなく、人手でこのツールを使う手順をまとめたものである。

## 📦 構成

| ファイル | 役割 |
| --- | --- |
| `main.py` | 入力をコピーして`export_onenote.ps1`を呼び、書き出されたページXMLをMarkdownに変換する |
| `export_onenote.ps1` | OneNoteのCOMでコピーをノートブックとして開き、ページXMLを書き出して閉じる |
| `references/conversion.md` | OneNoteの各要素をMarkdownでどう表すかの変換ルール |
| `SKILL.md` | コーディングエージェント向けの手順 |

## ✅ 前提条件

- Windowsで、デスクトップ版のOneNote（Microsoft 365またはOneNote 2016）がインストールされていること
  - Windows 10向けのOneNoteアプリはCOMで操作できないため使えない
- Windows PowerShell 5.1（`powershell.exe`）が使えること
- Python 3.12以上がインストールされていること
- 入力が`.one`のセクションファイルで、同じファイル名の入力が複数ないこと

> [!NOTE]
> 入力の`.one`は一時フォルダーへコピーしてから開くため、入力ファイルは変更されない。
> 変換に使った一時的なノートブックは、変換後に閉じられる。

## 🚀 使い方

1. PowerShellでリポジトリのルートに移動し、Pythonを確認する

   ```powershell
   # Pythonのバージョンを確認する
   python --version
   ```

   - 期待結果：Python 3.12以上が表示される

2. セクションファイルをMarkdownに変換する

   ```powershell
   # 各ページを1つのMarkdownファイルとして、出力先のセクション名のフォルダーに書き出す
   python .agents/skills/onenote2markdown/main.py `
     '<1つ目.one>' '<2つ目.one>' `
     --output-dir '<出力先フォルダー>'
   ```

   | 引数 | 内容 |
   | --- | --- |
   | `.one`（複数可） | 変換するセクションファイル。指定した順に読む |
   | `--output-dir` | 書き出すフォルダー。同じ名前のファイルは置き換え、それ以外のファイルは残す |

   出力は次の構成になる。

   ```text
   <出力先フォルダー>/
   └─ <セクション名>/
      ├─ 01-<ページタイトル>.md
      ├─ 02-<ページタイトル>.md
      └─ images/
         └─ 01-01.png      # 01ページ目の1つ目の画像
   ```

   - 期待結果：終了コードが0で、最後に`onenote2markdown sections=<セクション数> pages=<ページ数> ...`が表示される
   - 失敗条件：`ページを読み込めない`が表示された場合は、OneNoteを手動で起動してダイアログが出ていないかを確認してから再実行する

3. 書き出したMarkdownを開き、先頭行がページタイトルの見出し（`#`）になっていることを確認する

## 🧪 変換スクリプトを変更したとき

1. 単体テストを実行する

   ```powershell
   # ページXMLからMarkdownへの変換規則を検証する
   python tests/test_onenote2markdown.py
   ```

   - 期待結果：`OK`が表示される

2. markdown2onenoteのGFMサンプルを確認用のノートブックに変換し、そのセクションファイルをMarkdownへ戻す

   ```powershell
   # GFMのサンプルをOneNoteに変換し、書き出した.oneをMarkdownに戻す
   python .agents/skills/markdown2onenote/main.py `
     .agents/skills/markdown2onenote/tests/sample.md `
     --notebook 'onenote2markdown確認用' `
     --output "$env:TEMP\onenote2markdown-sample.one"
   python .agents/skills/onenote2markdown/main.py `
     "$env:TEMP\onenote2markdown-sample.one" `
     --output-dir "$env:TEMP\onenote2markdown-sample"
   ```

3. 書き出したMarkdownを[サンプル](../markdown2onenote/tests/sample.md)と見比べる
   - 期待結果：差分が、[変換ルール](references/conversion.md)の「Known
     limitations」に記載された内容だけである
4. 確認が終わったら、[markdown2onenoteのREADME](../markdown2onenote/README.md)の手順で確認用のノートブックを閉じて削除する

## 🛠️ トラブルシューティング

<!-- markdownlint-disable MD013 -->

| 症状 | 対処 |
| --- | --- |
| `New-Object -ComObject OneNote.Application`で失敗する | デスクトップ版のOneNoteがインストールされているかを確認する |
| `ページを読み込めない`が表示されて失敗する | OneNoteがセクションを読み込めていない。OneNoteを手動で起動してダイアログが出ていないかを確認し、再実行する |
| `0x800706BE`や`0x80080005`が表示されて失敗する | OneNote本体が異常終了しているか、起動できていない。OneNoteを手動で起動できることを確認してから再実行する |
| コードブロックの言語名がない | OneNoteには言語名が保存されないため、必要に応じて手で追記する |
| 相対リンクや目次がない | markdown2onenoteで作ったページでは、変換時に失われている。元のMarkdownを参照する |

<!-- markdownlint-enable MD013 -->

## 🔖 参考文献

- [OneNote 2013 developer reference](https://learn.microsoft.com/en-us/office/client-developer/onenote/onenote-home)
- [Application interface (OneNote)](https://learn.microsoft.com/en-us/office/client-developer/onenote/application-interface-onenote)
- [GitHub Flavored Markdown Spec](https://github.github.com/gfm/)
