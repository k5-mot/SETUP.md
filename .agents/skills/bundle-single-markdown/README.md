# 📦 bundle-single-markdown

指定した複数のディレクトリとファイルを、1つのMarkdownにまとめるツールである。
コード一式をAIに文脈として渡す用途を想定している。
本書は、Agent Skillとしてではなく、人手でこのツールを使う手順をまとめたものである。

## 🧾 出力の形

先頭にディレクトリツリーを置き、ファイルごとに、パスを見出し、内容をコードブロックとした節を続ける。

````markdown
# Bundle

## Files

```text
├─ src
│  └─ main.py
└─ README.md
```

## src/main.py

```python
print("hello")
```

## README.md

```markdown
# Sample
```
````

- コードブロックの言語は拡張子から決める
- ファイルの中にバッククォートが続く箇所がある場合は、それより長いフェンスで囲む
- バイナリ、UTF-8でないファイル、大きすぎるファイルは本文を含めず、`Skipped files`の節に理由とともに並べる

## ✅ 前提条件

- Python 3.12以上がインストールされていること（追加のパッケージは不要）
- ディレクトリを`.gitignore`に従って読む場合は、Gitがインストールされていること

> [!CAUTION]
> 出力にはファイルの内容がそのまま入る。`.env`や認証情報などの秘密情報を含むファイルは、`--exclude`で除外してからAIに渡す。

## 🚀 使い方

1. リポジトリのルートに移動する
   - 出力のパスは、カレントディレクトリからの相対パスで表示される
2. まとめるディレクトリとファイルを、出力したい順に指定して実行する

   ```powershell
   # ディレクトリとファイルを、指定した順に1つのMarkdownにまとめる
   python .agents/skills/bundle-single-markdown/main.py `
     '<ディレクトリ>' '<ファイル>' `
     --output '<出力先.md>' `
     --title '<題名>' `
     --exclude '<除外するglobパターン>'
   ```

   | 引数 | 内容 |
   | --- | --- |
   | ディレクトリ・ファイル（複数可） | まとめる対象。指定した順に並ぶ。同じファイルを重ねて指定しても1回だけ出力する |
   | `--output` | 書き出すMarkdown。必須。既存のファイルは置き換える |
   | `--title` | 先頭のレベル1見出し。省略すると`Bundle` |
   | `--exclude` | 除外するパスまたはファイル名のglobパターン。複数回指定できる |
   | `--max-bytes` | これより大きいファイルは本文を含めない。省略すると1,000,000バイト |

   - 期待結果：終了コードが0で、`bundle files=<件数> skipped=<件数> output=<出力先>`が表示される
   - 失敗条件：`not found`が表示された場合は、パスが正しいかを確認する

## 📂 ディレクトリの読み方

| 場所 | 対象になるファイル |
| --- | --- |
| Gitリポジトリの中 | Gitで管理しているファイルと、`.gitignore`で無視していない未追跡のファイル |
| Gitリポジトリの外 | 隠しファイル・隠しディレクトリ（`.`で始まるもの）と`__pycache__`以外のすべて |

各階層では、ディレクトリをファイルより先に、名前の順（大文字と小文字を区別する）に並べる。

## 💡 例

```powershell
# markdown2onenoteのSkillを、画像を除いて1つのMarkdownにまとめる
python .agents/skills/bundle-single-markdown/main.py `
  .agents/skills/markdown2onenote `
  --output "$env:TEMP\markdown2onenote.md" `
  --title 'markdown2onenote' `
  --exclude '*.png'
```

## 🔖 参考文献

- [git-ls-files Documentation](https://git-scm.com/docs/git-ls-files)
- [GitHub Flavored Markdown Spec - Fenced code blocks](https://github.github.com/gfm/#fenced-code-blocks)
