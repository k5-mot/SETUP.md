# 📓 markdown2onenote

GitHub Flavored Markdown（GFM）をOneNoteのページに変換し、セクションファイル（`.one`）として書き出すツールである。
Markdown 1ファイルが1ページになる。
本書は、Agent Skillとしてではなく、人手でこのツールを使う手順をまとめたものである。

## 📦 構成

| ファイル | 役割 |
| --- | --- |
| `main.py` | MarkdownをPandocで解析してOneNoteのページXMLを作り、`publish_onenote.ps1`を呼ぶ |
| `publish_onenote.ps1` | OneNoteのCOMでノートブックとセクションを開き、ページを登録して`.one`を書き出す |
| `references/conversion.md` | Markdownの各記法をOneNoteでどう表示するかの変換ルール |
| `tests/sample.md` | GFMの全記法を含む、変換確認用のサンプル |
| `SKILL.md` | コーディングエージェント向けの手順 |

## ✅ 前提条件

- Windowsで、デスクトップ版のOneNote（Microsoft 365またはOneNote 2016）がインストールされていること
  - Windows 10向けのOneNoteアプリはCOMで操作できないため使えない
- Windows PowerShell 5.1（`powershell.exe`）が使えること
  - PowerShell 7ではOneNoteのCOM呼び出しが失敗するため、`main.py`は常にWindows PowerShell 5.1を呼ぶ
- Python 3.12以上と、Pandocがインストールされていること
- 変換するMarkdownがUTF-8で、ページタイトルにするレベル1見出し（`#`）か、Front Matterの`title`を持つこと

> [!CAUTION]
> 書き出し先のセクションは、変換のたびにページごと完全に削除されてから作り直される（OneNoteのごみ箱にも残らない）。
> OneNote上で手作業で編集した内容は残らないため、編集はMarkdown側で行う。

## 🚀 使い方

1. PowerShellでリポジトリのルートに移動し、PythonとPandocを確認する

   ```powershell
   # PythonとPandocのバージョンを確認する
   python --version
   pandoc --version

   # PandocがGitHubのアラート記法に対応していることを確認する（+alerts と表示されること）
   pandoc --list-extensions=gfm | Select-String alerts
   ```

   - 期待結果：Python 3.12以上が表示され、`+alerts`が表示される
   - 失敗条件：`+alerts`が表示されない場合は、Pandocを新しいバージョンに更新する

2. Markdownを変換し、セクションファイルを書き出す

   ```powershell
   # Markdownを1ファイル1ページとしてOneNoteへ登録し、セクションを.oneファイルに書き出す
   python .agents/skills/markdown2onenote/main.py `
     '<1ページ目.md>' '<2ページ目.md>' `
     --notebook '<ノートブック名>' `
     --section '<セクション名>' `
     --output '<出力先.one>'
   ```

   | 引数 | 内容 |
   | --- | --- |
   | Markdown（複数可） | ページにするMarkdown。指定した順にページが並ぶ |
   | `--notebook` | 登録先のノートブック名。OneNoteの既定のノートブック保存先に開く（なければ作成する） |
   | `--section` | 登録先のセクション名。省略すると`--output`のファイル名（拡張子なし）になる |
   | `--output` | 書き出す`.one`ファイル。既存のファイルは置き換える |

   - 期待結果：終了コードが0で、`onenote pages=<ページ数> output=<出力先>`が表示される
   - 失敗条件：`UpdatePageContent`のエラーが表示された場合は、エラーメッセージを添えて変換ルールの不具合として報告する

3. OneNoteで、指定したノートブックとセクションにページができていることを確認する

## 🔍 変換結果をPDFで確認する

レイアウトを確認したい場合や、OneNoteの画面を共有できない場合は、ページをPDFに書き出して確認する。

1. Windows PowerShell 5.1を起動する

   ```powershell
   # OneNoteのCOMを使うため、Windows PowerShell 5.1を起動する
   powershell.exe -NoProfile
   ```

2. ページ名で対象のページを探し、PDFに書き出す

   ```powershell
   # ページ名に指定した文字列を含む最初のページを、PDFに書き出す
   $Title = '<ページタイトルの一部>'
   $Pdf = "$env:TEMP\onenote-check.pdf"
   $OneNote = New-Object -ComObject OneNote.Application
   $Xml = ''
   $OneNote.GetHierarchy('', 4, [ref]$Xml)   # すべてのページまで取得する
   $Ns = @{ one = 'http://schemas.microsoft.com/office/onenote/2013/onenote' }
   $Page = (Select-Xml -Content $Xml -XPath '//one:Page' -Namespace $Ns |
       Where-Object { $_.Node.name -like "*$Title*" } | Select-Object -First 1).Node
   # Publishは既存のファイルを上書きできないため、先に削除する
   Remove-Item -LiteralPath $Pdf -Force -ErrorAction SilentlyContinue
   $OneNote.Publish($Page.ID, $Pdf, 3, '')   # 3はPDF形式
   Invoke-Item $Pdf
   ```

   - 期待結果：PDFが開き、ページの内容が表示される
   - 失敗条件：`$Page`が空でエラーになる場合は、`$Title`がページ名に含まれているかを確認する

> [!NOTE]
> PDFでは、ページタイトルの絵文字が□で表示される。OneNoteには正しく保存されており、PDF書き出し側の制限である。

## 🧪 変換スクリプトを変更したとき

`main.py`を変更した場合は、GFMの全記法を含むサンプルを確認用のノートブックに変換し、各節が意図どおりに表示されることを確認する。

1. サンプルを確認用のノートブックに変換する

   ```powershell
   # GFMのサンプルを確認用のノートブックに変換する（.oneは一時フォルダーに書き出す）
   python .agents/skills/markdown2onenote/main.py `
     .agents/skills/markdown2onenote/tests/sample.md `
     --notebook 'markdown2onenote確認用' `
     --output "$env:TEMP\markdown2onenote-sample.one"
   ```

2. 「変換結果をPDFで確認する」の手順で、`$Title = 'GFM記法'`としてPDFに書き出す
3. PDFの各節を、[変換ルール](references/conversion.md)と見比べる
4. 確認が終わったら、Windows PowerShell 5.1で確認用のノートブックを閉じ、フォルダーごと削除する

   ```powershell
   # 確認用のノートブックをOneNoteで閉じ、保存先のフォルダーを削除する
   $Name = 'markdown2onenote確認用'
   $OneNote = New-Object -ComObject OneNote.Application
   $Xml = ''
   $OneNote.GetHierarchy('', 1, [ref]$Xml)   # ノートブックだけを取得する
   $Ns = @{ one = 'http://schemas.microsoft.com/office/onenote/2013/onenote' }
   $Notebook = (Select-Xml -Content $Xml -XPath '//one:Notebook' `
       -Namespace $Ns |
       Where-Object { $_.Node.name -eq $Name }).Node
   $OneNote.CloseNotebook($Notebook.ID)
   Remove-Item -LiteralPath $Notebook.path -Recurse -Force
   ```

   - 期待結果：OneNoteのノートブック一覧から確認用のノートブックが消える

## 🛠️ トラブルシューティング

<!-- markdownlint-disable MD013 -->

| 症状 | 対処 |
| --- | --- |
| `pandoc`が見つからない | Pandocをインストールし、PowerShellを開き直す |
| アラート（`> [!NOTE]`など）が引用として表示される | Pandocが古い。`pandoc --list-extensions=gfm`に`+alerts`が表示されるバージョンへ更新する |
| `New-Object -ComObject OneNote.Application`で失敗する | デスクトップ版のOneNoteがインストールされているかを確認する |
| `セクションファイルが保存されない`が表示されて失敗する | OneNoteがセクションをディスクに保存できていない。OneNoteを手動で起動してダイアログが出ていないかを確認し、OneNoteを終了してから再実行する |
| `0x800706BE`や`0x80080005`が表示されて失敗する | OneNote本体が異常終了しているか、起動できていない。イベントビューアーの「Windowsログ > Application」に`ONENOTE.EXE`のエラーが記録されているかを確認する。OneNoteを手動で起動できることを確認してから再実行し、解消しない場合はOfficeを修復する |
| 画像が表示されない | ローカルの画像は、Markdownファイルのあるフォルダーからの相対パスで読む。PNG、JPEG、GIF以外とWeb上の画像は、リンクとして表示される |

<!-- markdownlint-enable MD013 -->

## 🔖 参考文献

- [OneNote 2013 developer reference](https://learn.microsoft.com/en-us/office/client-developer/onenote/onenote-home)
- [Application interface (OneNote)](https://learn.microsoft.com/en-us/office/client-developer/onenote/application-interface-onenote)
- [Pandoc User's Guide](https://pandoc.org/MANUAL.html)
- [GitHub Flavored Markdown Spec](https://github.github.com/gfm/)
