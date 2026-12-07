<!-- markdownlint-disable MD013 MD033 -->

# 🚀 Windows開発環境セットアップ 2026年度版

## 📝 概要

Windows 11上に、PowerShell 7、VSCode、Python/Node.js、コーディングエージェント、OpenSpecなどの開発環境を構築する手順書である。

| 手順 | 実施する場面 |
| --- | --- |
| 1.～8.、10.、11. | PCごとに1回実施する（基本環境の構築） |
| 9. | ローカルLLMを使う場合に、利用するコーディングエージェントの分だけ実施する |
| 12.、13. | プロジェクトごとに、プロジェクトのルートで実施する |

## 📑 目次

- [📝 概要](#-概要)
- [✅ 前提条件](#-前提条件)
- [🧰 インストールするツール](#-インストールするツール)
- [1. テレメトリーを無効化する](#1-テレメトリーを無効化する)
- [2. wingetで開発ツールをインストールする](#2-wingetで開発ツールをインストールする)
- [3. craneをインストールする](#3-craneをインストールする)
- [4. miseで、Python/Node.jsをインストールする](#4-miseでpythonnodejsをインストールする)
- [5. npmパッケージをインストール](#5-npmパッケージをインストール)
- [6. pipパッケージをインストール](#6-pipパッケージをインストール)
- [7. VSCode 拡張機能をインストールする](#7-vscode-拡張機能をインストールする)
- [8. VSCode の設定を追加する](#8-vscode-の設定を追加する)
- [9. コーディングエージェントにローカルLLMを設定する](#9-コーディングエージェントにローカルllmを設定する)
  - [GitHub Copilotで使う場合](#-github-copilotで使う場合)
  - [Codexで使う場合](#-codexで使う場合)
  - [Claude Codeで使う場合](#-claude-codeで使う場合)
  - [Zoo Codeで使う場合](#-zoo-codeで使う場合)
  - [Piで使う場合](#-piで使う場合)
  - [OpenAI互換LLMサーバとの接続を確認する](#-openai互換llmサーバとの接続を確認する)
  - [設定を反映する](#-設定を反映する)
- [10. 重複したPATHを除去](#10-重複したpathを除去)
- [11. 動作確認](#11-動作確認)
- [12. 有用なAgent Skillsをインストール](#12-有用なagent-skillsをインストール)
  - [Matt Pocock Skills](#-matt-pocock-skills)
  - [Graphify](#-graphify)
  - [agent-browser](#-agent-browser)
  - [プログラミング系スキル](#-プログラミング系スキル)
  - [導入したSkillsを確認する](#-導入したskillsを確認する)
- [13. OpenSpecをプロジェクトに導入](#13-openspecをプロジェクトに導入)
- [🩺 トラブルシューティング](#-トラブルシューティング)
- [🔖 参考文献](#-参考文献)

## ✅ 前提条件

本書は、Windowsの基本操作ができる新人エンジニアを想定読者とする。
以下を前提とする。

- Windows 11（x64）であること
- 一般ユーザ権限のPowerShellで実行できること（管理者権限は不要）
- インターネットに接続できること
- wingetが利用できること
- 9.でローカルLLMを使う場合は、OpenAI互換API（OpenAIのAPIと同じ形式で呼び出せるAPI）を提供するLLMサーバ（vLLMなど）が起動していること

作業は以下のとおり進める。

- スタートメニューで「PowerShell」と入力し、「Windows PowerShell」を起動する。「管理者として実行」は使わない
- 4.以降は、2.でインストールした「PowerShell 7」（`pwsh`）で実行してもよい
- コードブロックは、ブロック全体をコピーしてPowerShellに貼り付け、Enterキーで実行する
- `<api-key>`や`<project-root>`などの`<...>`は自分の環境の値に置き換える。それ以外は原則として編集しない
- エラー（赤字のメッセージ）が表示された場合は、次の手順へ進まない
- 「PowerShellを開き直す」と書かれた箇所では、PowerShellのウィンドウをすべて閉じてから起動し直す

以下で前提条件を確認する。

```powershell
# 1. OSが Windows 11、アーキテクチャが AMD64（x64）であることを確認
(Get-CimInstance Win32_OperatingSystem).Caption
$env:PROCESSOR_ARCHITECTURE
# 2. winget が利用できることを確認
winget --version
```

`Microsoft Windows 11 ...`、`AMD64`、`v1.x.x`のように表示されれば問題ない。
いずれかを満たさない場合は作業を開始せず、PCの管理者に相談する。

## 🧰 インストールするツール

- **基本ツール（手順 2、3）**
  - [Git](https://gitforwindows.org/)：ソースコードのバージョン管理
  - [PowerShell 7](https://learn.microsoft.com/ja-jp/powershell/scripting/install/installing-powershell-on-windows)：コマンド実行・作業自動化
  - [VSCode](https://code.visualstudio.com/)：ソースコード編集
  - [mise](https://mise.jdx.dev/)：開発ツールのバージョン管理
  - [uv](https://docs.astral.sh/uv/)：Pythonのパッケージ・環境管理
  - [jq](https://jqlang.org/)：JSONデータの処理
  - [Pandoc](https://pandoc.org/)：ドキュメント形式の変換
  - [ripgrep](https://github.com/BurntSushi/ripgrep)：ファイル内の高速検索
  - [crane](https://github.com/google/go-containerregistry/blob/main/cmd/crane/doc/crane.md)：コンテナイメージの操作
- **実行環境（手順 4）**
  - [Python 3.14](https://www.python.org/downloads/)
  - [Node.js 24](https://nodejs.org/en/download)
- **npmパッケージ（手順 5、12、13）**
  - [OpenCode](https://opencode.ai/docs/)（`@opencode/cli`）
  - [Codex](https://github.com/openai/codex)（`@openai/codex`）
  - [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview)（`@anthropic-ai/claude-code`）
  - [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/use-copilot-cli)（`@github/copilot`）
  - [Pi](https://pi.dev/)（`@earendil-works/pi-coding-agent`）
  - [Pi Agent Companion](https://pi.dev/packages/pi-vscode-sr)（`pi-vscode-sr`）：手順 9でPiパッケージとして導入
  - [`git-cz`](https://github.com/streamich/git-cz)
  - [`markdownlint-cli2`](https://github.com/DavidAnson/markdownlint-cli2)
  - [`pnpm`](https://pnpm.io/)
  - [`typescript`](https://www.typescriptlang.org/)
  - [`tsx`](https://tsx.is/)
  - [`vite-plus`](https://viteplus.dev/guide)
  - [OpenSpec 1.17.0](https://github.com/Fission-AI/OpenSpec)（`@fission-ai/openspec`）：仕様駆動開発の支援
  - [`agent-browser`](https://github.com/vercel-labs/agent-browser)
- **pipパッケージ（手順 6）**
  - [`ruff`](https://docs.astral.sh/ruff/)
  - [`pre-commit`](https://pre-commit.com/)
  - [`pytest`](https://docs.pytest.org/en/stable/)
  - [`codespell`](https://pypi.org/project/codespell/)
  - [`yamllint`](https://pypi.org/project/yamllint/)
  - [Graphify](https://github.com/Graphify-Labs/graphify)（`graphifyy`）：コードベースの構造解析
- **VSCode拡張機能（手順 7）**
  - [`GitHub.copilot`](https://marketplace.visualstudio.com/items?itemName=GitHub.copilot)
  - [`GitHub.copilot-chat`](https://marketplace.visualstudio.com/items?itemName=GitHub.copilot-chat)
  - [`ZooCodeOrganization.zoo-code`](https://marketplace.visualstudio.com/items?itemName=ZooCodeOrganization.zoo-code)
  - [`anthropic.claude-code`](https://marketplace.visualstudio.com/items?itemName=anthropic.claude-code)
  - [`openai.chatgpt`](https://marketplace.visualstudio.com/items?itemName=openai.chatgpt)
  - [`sst-dev.opencode-v2`](https://marketplace.visualstudio.com/items?itemName=sst-dev.opencode-v2)
  - [`serhioromano.vscode-pi-sr`](https://marketplace.visualstudio.com/items?itemName=serhioromano.vscode-pi-sr)
  - [`ms-vscode-remote.remote-wsl`](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-wsl)
  - [`ms-vscode-remote.remote-containers`](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
  - [`ms-vscode-remote.remote-ssh`](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-ssh)
  - [`ms-vscode.remote-server`](https://marketplace.visualstudio.com/items?itemName=ms-vscode.remote-server)
  - [`ms-vscode-remote.vscode-remote-extensionpack`](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.vscode-remote-extensionpack)
  - [`ms-python.python`](https://marketplace.visualstudio.com/items?itemName=ms-python.python)
  - [`ms-python.vscode-pylance`](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance)
  - [`charliermarsh.ruff`](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff)
  - [`DavidAnson.vscode-markdownlint`](https://marketplace.visualstudio.com/items?itemName=DavidAnson.vscode-markdownlint)
  - [`bierner.markdown-mermaid`](https://marketplace.visualstudio.com/items?itemName=bierner.markdown-mermaid)
  - [`redhat.vscode-yaml`](https://marketplace.visualstudio.com/items?itemName=redhat.vscode-yaml)
  - [`tamasfe.even-better-toml`](https://marketplace.visualstudio.com/items?itemName=tamasfe.even-better-toml)
- **追加ツール・Agent Skills（手順 12）**
  - [agent-browser用ブラウザ](https://github.com/vercel-labs/agent-browser)
  - [Matt Pocock Skills](https://github.com/mattpocock/skills)
  - [Graphify](https://github.com/Graphify-Labs/graphify)
  - [React](https://github.com/vercel-labs/agent-skills)
  - [Python](https://github.com/trailofbits/skills)
  - [Java / Spring Boot](https://github.com/github/awesome-copilot)
  - [Ponytail関連のSkills](https://github.com/DietrichGebert/ponytail)

## 1. テレメトリーを無効化する

各ツールが利用状況を外部へ送信しないよう、最初にテレメトリー（利用状況の自動送信）無効化用の環境変数をユーザ環境変数に設定する。
環境変数は、プログラムが起動時に読み込む設定値である。ユーザ環境変数に設定した値は、自分のユーザで起動するプログラムに適用される。

1. テレメトリー無効化用の環境変数を、ユーザ環境変数に設定する

   ```powershell
   # 1. 共通
   [Environment]::SetEnvironmentVariable("DO_NOT_TRACK", "1", "User")
   # 2. OpenSpec
   [Environment]::SetEnvironmentVariable("OPENSPEC_TELEMETRY", "0", "User")
   # 3. skills CLI / Claude Code
   [Environment]::SetEnvironmentVariable("DISABLE_TELEMETRY", "1", "User")
   # 4. Claude Code
   [Environment]::SetEnvironmentVariable("DISABLE_ERROR_REPORTING", "1", "User")
   [Environment]::SetEnvironmentVariable("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "1", "User")
   # 5. PowerShell 7
   [Environment]::SetEnvironmentVariable("POWERSHELL_TELEMETRY_OPTOUT", "1", "User")
   ```

## 2. wingetで開発ツールをインストールする

1. wingetで開発ツールをインストールする

   ```powershell
   # 1. インストールするパッケージを列挙
   $PackageIds = @(
     'Git.Git'
     'Microsoft.PowerShell'
     'Microsoft.VisualStudioCode'
     'jdx.mise'
     'astral-sh.uv'
     'jqlang.jq'
     'JohnMacFarlane.Pandoc'
     'BurntSushi.ripgrep.MSVC'
   )

   # 2. wingetでパッケージをインストール
   foreach ($PackageId in $PackageIds) {
     winget install --exact --id $PackageId --source winget --scope user --accept-source-agreements --accept-package-agreements --disable-interactivity
   }
   ```

- インストール時にPATHが追加されない場合の対処：

> [!WARNING]
> **対処1：ポータブル版のツールを`WinGet\Links`にリンクし、PATHに追加する**
>
> ```powershell
> # 1. リンクの作成先を作成し、ユーザ環境変数 PATH に追加
> $Links = "$env:LOCALAPPDATA\Microsoft\WinGet\Links"
> New-Item -ItemType Directory -Path $Links -Force | Out-Null
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$Links", "User")
> # 2. mise
> New-Item -ItemType HardLink -Path "$Links\mise.exe" -Target "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\jdx.mise_Microsoft.Winget.Source_8wekyb3d8bbwe\mise\bin\mise.exe" -Force | Out-Null
> # 3. uv
> New-Item -ItemType HardLink -Path "$Links\uv.exe" -Target "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe\uv.exe" -Force | Out-Null
> New-Item -ItemType HardLink -Path "$Links\uvx.exe" -Target "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe\uvx.exe" -Force | Out-Null
> # 4. jq
> New-Item -ItemType HardLink -Path "$Links\jq.exe" -Target "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\jqlang.jq_Microsoft.Winget.Source_8wekyb3d8bbwe\jq.exe" -Force | Out-Null
> # 5. ripgrep（展開先のディレクトリ名にバージョンを含むため、ワイルドカードで指定）
> New-Item -ItemType HardLink -Path "$Links\rg.exe" -Target "$((Resolve-Path "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\BurntSushi.ripgrep.MSVC_Microsoft.Winget.Source_8wekyb3d8bbwe\ripgrep-*-x86_64-pc-windows-msvc").Path)\rg.exe" -Force | Out-Null
> ```

<!-- 2つのアラートを別のブロックとして表示するための区切り -->

> [!WARNING]
> **対処2：各ツールのディレクトリをPATHに追加する**
>
> ```powershell
> # 1. Git
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:LOCALAPPDATA\Programs\Git\cmd", "User")
> # 2. PowerShell 7（msix のため、実行エイリアスのディレクトリ）
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:LOCALAPPDATA\Microsoft\WindowsApps", "User")
> # 3. VSCode
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin", "User")
> # 4. mise
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:LOCALAPPDATA\Microsoft\WinGet\Packages\jdx.mise_Microsoft.Winget.Source_8wekyb3d8bbwe\mise\bin", "User")
> # 5. uv
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:LOCALAPPDATA\Microsoft\WinGet\Packages\astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe", "User")
> # 6. jq
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:LOCALAPPDATA\Microsoft\WinGet\Packages\jqlang.jq_Microsoft.Winget.Source_8wekyb3d8bbwe", "User")
> # 7. Pandoc
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:LOCALAPPDATA\Pandoc", "User")
> # 8. ripgrep（展開先のディレクトリ名にバージョンを含むため、ワイルドカードで指定）
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$((Resolve-Path "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\BurntSushi.ripgrep.MSVC_Microsoft.Winget.Source_8wekyb3d8bbwe\ripgrep-*-x86_64-pc-windows-msvc").Path)", "User")
> ```

## 3. craneをインストールする

- [crane](https://github.com/google/go-containerregistry/blob/main/cmd/crane/doc/crane.md)

1. craneをダウンロードして`$HOME\.local\bin`へ展開し、ユーザ環境変数PATHに追加する

   ```powershell
   # 1. インストール先ディレクトリを作成
   New-Item -ItemType Directory -Path "$HOME\.local\bin" -Force | Out-Null
   # 2. crane をダウンロードして展開
   curl.exe -fsSL -o "$env:TEMP\crane.tar.gz" https://github.com/google/go-containerregistry/releases/download/v0.22.1/go-containerregistry_Windows_x86_64.tar.gz; tar -xzf "$env:TEMP\crane.tar.gz" -C "$HOME\.local\bin" crane.exe
   # 3. ユーザ環境変数 PATH に追加
   [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$HOME\.local\bin", "User")
   ```

2. **PowerShellを開き直す**
   - 1.から3.で設定したユーザ環境変数（テレメトリー無効化、PATH）は、設定後に起動したPowerShellにだけ反映される
   - 4.で`mise`を認識させるため、開き直してから次の手順へ進む
3. 開き直したPowerShellで、2.と3.でインストールしたツールを確認する

   ```powershell
   # 2.と3.でインストールした主なツールのバージョンを確認
   git --version
   mise --version
   crane version
   ```

   `git version 2.x.x`、`2026.x.x ...`、`0.x.x`のようにバージョンが表示されれば完了。
   「認識されません」と表示された場合は、次の手順へ進まない。

## 4. miseで、Python/Node.jsをインストールする

miseは、shims（`python`や`node`などのコマンドを、miseが管理するバージョンへ振り分ける中継用の実行ファイル）を通してPython/Node.jsを実行する。

1. Python 3.14とNode.js 24 LTSをインストールし、miseのshimsをユーザ環境変数PATHの先頭に追加する

   ```powershell
   # 1. Python 3.14 と Node.js 24 LTS をインストール
   mise use --global python@3.14 node@24

   # 2. shims を更新
   mise reshim

   # 3. ユーザ環境変数 PATH の先頭に mise の shims を追加
   [Environment]::SetEnvironmentVariable("Path", "$env:LOCALAPPDATA\mise\shims;" + [Environment]::GetEnvironmentVariable("Path", "User"), "User")
   ```

2. miseのshimsのPATHを反映するため、**PowerShellを開き直す**
3. 開き直したPowerShellで、Python/Node.jsを確認する

   ```powershell
   # Python と Node.js のバージョンを確認
   python --version
   node --version
   ```

   `Python 3.14.x`、`v24.x.x`が表示されれば完了。エラーが表示された場合は、次の手順へ進まない。

## 5. npmパッケージをインストール

npmは、Node.jsのパッケージ管理ツールである。`--global`を付けると、どのディレクトリからでも使えるコマンドとしてインストールする。

1. npmパッケージをまとめてインストールし、インストールしたコマンドをmiseのshimsに反映する

   ```powershell
   # 1. npm パッケージをまとめてインストール
   npm install --global @opencode/cli @openai/codex @anthropic-ai/claude-code @github/copilot @earendil-works/pi-coding-agent git-cz markdownlint-cli2 pnpm typescript tsx vite-plus
   # 2. インストールしたコマンドを mise の shims に反映
   mise reshim
   ```

2. インストールしたnpmパッケージを確認する

   ```powershell
   # インストールした npm パッケージを確認
   npm ls --global --depth=0
   ```

   `npm error`が表示されず、一覧にインストールしたパッケージがすべて表示されれば完了。

## 6. pipパッケージをインストール

pipは、Pythonのパッケージ管理ツールである。

1. pipパッケージをまとめてインストールし、インストールしたコマンドをmiseのshimsに反映する

   ```powershell
   # 1. pip パッケージをまとめてインストール
   python -m pip install ruff pre-commit pytest codespell yamllint graphifyy
   # 2. インストールしたコマンドを mise の shims に反映
   mise reshim
   ```

2. インストールしたpipパッケージを確認する

   ```powershell
   # インストールした pip パッケージを確認
   python -m pip show ruff pre-commit pytest codespell yamllint graphifyy
   ```

   各パッケージの`Name:`と`Version:`が表示されれば完了。`WARNING: Package(s) not found`が表示された場合は、次の手順へ進まない。

## 7. VSCode 拡張機能をインストールする

1. VSCode拡張機能をインストールする

   ```powershell
   # 1. VSCode 拡張機能を列挙
   $ExtensionIds = @(
     'GitHub.copilot'
     'GitHub.copilot-chat'
     'ZooCodeOrganization.zoo-code'
     'anthropic.claude-code'
     'openai.chatgpt'
     'sst-dev.opencode-v2'
     'serhioromano.vscode-pi-sr'
     'ms-vscode-remote.remote-wsl'
     'ms-vscode-remote.remote-containers'
     'ms-vscode-remote.remote-ssh'
     'ms-vscode.remote-server'
     'ms-vscode-remote.vscode-remote-extensionpack'
     'ms-python.python'
     'ms-python.vscode-pylance'
     'charliermarsh.ruff'
     'DavidAnson.vscode-markdownlint'
     'bierner.markdown-mermaid'
     'redhat.vscode-yaml'
     'tamasfe.even-better-toml'
   )

   # 2. VSCode 拡張機能をインストール
   foreach ($ExtensionId in $ExtensionIds) {
       code --install-extension $ExtensionId --force
   }
   ```

2. インストール結果を確認する

   ```powershell
   # インストールした VSCode 拡張機能を確認
   code --list-extensions --show-versions
   ```

   一覧に、列挙した拡張機能がすべて`<拡張機能ID>@<バージョン>`の形式で表示されれば完了。

## 8. VSCode の設定を追加する

ユーザ設定（全プロジェクト共通の設定）の`settings.json`に、以下の設定を追加する。ワークスペース設定（`.vscode\settings.json`）ではない。

1. VSCodeを起動する
2. `Ctrl+Shift+P`を押し、`Preferences: Open User Settings (JSON)`を選ぶ
3. 開いた`settings.json`に、下記の`{ }`の中身（設定の行）を追加する
   - 既存の設定は消さない。ファイル全体を下記で置き換えるのではなく、既存の`{ }`の中に追記する
   - 同じキーがすでにある場合は、既存の行の値を下記の値に書き換え、同じキーを2回書かない
   - 各設定の行は`,`で区切る。既存の最後の行の末尾に`,`を付けてから追記する

   ```json
   {
       // Windows デフォルトのターミナルを PowerShell にする.
       "terminal.integrated.defaultProfile.windows": "PowerShell",
       // Workspace Trust は有効のままにする。
       "security.workspace.trust.enabled": true,
       "security.workspace.trust.untrustedFiles": "prompt",
       // テレメトリーを無効化.
       "telemetry.telemetryLevel": "off",
       "telemetry.feedback.enabled": false,
       "workbench.enableExperiments": false,
       "docker-compose.enableTelemetry": false,
       "ox-ide.enableTelemetry": false,
       // 余計な UI を無効化.
       "chat.titleBar.signIn.enabled": false,
       "chat.titleBar.openInAgentsWindow.enabled": false,
       "chat.commandCenter.enabled": false,
       "workbench.settings.showAISearchToggle": false,
       "chat.viewTitle.enabled": false,
       // GitHub Copilot のローカル LLM を有効化.
       "chat.agentHost.byokModels.enabled": true,
       "chat.agentHost.allowSignedOutWhenUsable": true,
       "chat.byokUtilityModelDefault": "mainAgent",
       // ワークスペース外への書き込みには承認を要求。
       "chat.tools.terminal.blockDetectedFileWrites": "outsideWorkspace",
       // Agent のターミナルコマンドを勝手に承認しない.
       "chat.tools.terminal.enableAutoApprove": true,
       "chat.tools.global.autoApprove": false
   }
   ```

4. `Ctrl+S`で保存する。保存後、赤い波線が表示された場合は、`,`や`{ }`の過不足を確認する

## 9. コーディングエージェントにローカルLLMを設定する

OpenAI互換APIを提供するローカルLLMサーバ（vLLMなど）に接続する。
以下の節のうち、利用するコーディングエージェントの節だけを実施すればよい。
LLMサーバの構築は本書の対象外である。

- URL: `http://localhost:8000/v1`
- APIキー: `<api-key>`
- モデルID: `<model-id>`

以下のプレースホルダーは、`< >`を含めて実際の値に置き換えてから実行する。そのまま実行しない。
APIキー、モデルID、URLは、LLMサーバの管理者または管理ドキュメントで確認する。

| プレースホルダー | 意味 | 置換例 |
| --- | --- | --- |
| `<api-key>` | LLMサーバから発行されたAPIキー | `sk-xxxxxxxx` |
| `<model-id>` | LLMサーバで利用可能なモデルID | `Qwen/Qwen3-Coder-30B-A3B-Instruct` |
| `localhost` | 自分のPCを指すホスト名。別のサーバのLLMを使う場合は、そのホスト名に置き換える | `llm.example.local` |

実際のAPIキーは、本書やGitリポジトリ、チャットなどに記載しない。

### 💙 GitHub Copilotで使う場合

1. `Ctrl+Shift+P`から`Chat: Manage Language Models`を開く
2. `Add Models`から`Custom Endpoint`を選ぶ
3. API Typeに`Chat Completions`を選ぶ
4. URLに`http://localhost:8000/v1/chat/completions`を設定する
5. API Keyに`<api-key>`、Model IDに`<model-id>`を設定する
6. Tool Calling対応モデルの場合は`toolCalling`を有効にする
7. Model Pickerから追加したモデルを選ぶ

### 💚 Codexで使う場合

Codexは、OpenAI互換APIのうちResponses API（`/v1/responses`）で接続する。

1. CodexがAPIキーを参照するユーザ環境変数を設定する

   ```powershell
   # Codex が参照するAPIキーをユーザ環境変数に設定
   [Environment]::SetEnvironmentVariable("LITELLM_MASTER_API_KEY", "<api-key>", "User")
   ```

2. `%USERPROFILE%\.codex\config.toml`をVSCodeで開く。ファイルがない場合は空のファイルを作成する

   ```powershell
   # config.toml がなければ空のファイルを作成し、VSCode で開く
   New-Item -ItemType Directory -Path "$HOME\.codex" -Force | Out-Null
   if (-not (Test-Path -LiteralPath "$HOME\.codex\config.toml")) { New-Item -ItemType File -Path "$HOME\.codex\config.toml" | Out-Null }
   code "$HOME\.codex\config.toml"
   ```

3. 開いた`config.toml`に以下を追加し、`Ctrl+S`で保存する
   - 既存の設定は消さずに追記する
   - `model`と`model_provider`は、ファイル内の最初の`[...]`の行より前に書く。すでにある場合は、その行の値を書き換える
   - `[model_providers.local]`がすでにある場合は、そのブロックを下記の内容に書き換える

   ```toml
   # 1. ローカルLLMをデフォルトのモデルプロバイダーにする
   model = "<model-id>"
   model_provider = "local"

   # 2. APIキーは上で設定した環境変数 LITELLM_MASTER_API_KEY から読み込む
   [model_providers.local]
   name = "Local LLM"
   base_url = "http://localhost:8000/v1"
   env_key = "LITELLM_MASTER_API_KEY"
   ```

### 🧡 Claude Codeで使う場合

Claude CodeはOpenAI互換APIではなく、Anthropic Messages API（`/v1/messages`）で接続する。
vLLMはMessages APIにも対応しているため、同じサーバに接続できる。
接続先には`/v1`を含めない。

1. Claude Codeの接続先、APIキー、モデルをユーザ環境変数に設定する

   ```powershell
   # Claude Code の接続先、APIキー、モデルをユーザ環境変数に設定
   [Environment]::SetEnvironmentVariable("ANTHROPIC_BASE_URL", "http://localhost:8000", "User")
   [Environment]::SetEnvironmentVariable("ANTHROPIC_AUTH_TOKEN", "<api-key>", "User")
   [Environment]::SetEnvironmentVariable("ANTHROPIC_MODEL", "<model-id>", "User")
   ```

2. [設定を反映する](#-設定を反映する)に従って、`claude`やVSCodeを起動し直す

### 💜 Zoo Codeで使う場合

1. VSCodeの左側のアクティビティバーからZoo Codeを開き、`Settings`(⚙️)を開く
2. `Providers` タブを開く
3. 以下を入力する
   - `API Provider`: `OpenAI Compatible`
   - `Base URL`: `http://localhost:8000/v1`
   - `API Key`: `<api-key>`
   - `Model ID`: `<model-id>`

### 🤍 Piで使う場合

Piは、OpenAI互換API（`/v1/chat/completions`）で接続する。

1. PiがAPIキーを参照するユーザ環境変数を設定する（Codexと同じ環境変数を使う）

   ```powershell
   # Pi が参照するAPIキーをユーザ環境変数に設定
   [Environment]::SetEnvironmentVariable("LITELLM_MASTER_API_KEY", "<api-key>", "User")
   ```

2. `%USERPROFILE%\.pi\agent\models.json`をVSCodeで開く。ファイルがない場合は空のファイルを作成する

   ```powershell
   # models.json がなければ空のファイルを作成し、VSCode で開く
   New-Item -ItemType Directory -Path "$HOME\.pi\agent" -Force | Out-Null
   if (-not (Test-Path -LiteralPath "$HOME\.pi\agent\models.json")) { New-Item -ItemType File -Path "$HOME\.pi\agent\models.json" | Out-Null }
   code "$HOME\.pi\agent\models.json"
   ```

3. 開いた`models.json`に以下を設定し、`Ctrl+S`で保存する
   - ファイルが空の場合は、以下をそのまま貼り付ける
   - すでに`"providers"`がある場合は、その`{ }`の中に`"local"`のブロックだけを追記する
   - `"apiKey"`の`$LITELLM_MASTER_API_KEY`は、1.で設定した環境変数を読み込む指定であり、実際のAPIキーに置き換えない

   ```json
   {
       "providers": {
           "local": {
               "baseUrl": "http://localhost:8000/v1",
               "api": "openai-completions",
               "apiKey": "$LITELLM_MASTER_API_KEY",
               "models": [
                   { "id": "<model-id>" }
               ]
           }
       }
   }
   ```

4. [設定を反映する](#-設定を反映する)に従ってPowerShellを開き直し、Piを起動する

   ```powershell
   # Pi を起動
   pi
   ```

5. Piの画面で`/model`を実行して`<model-id>`を選び、`Ctrl+S`で新しいセッションの既定のモデルとして保存する
6. Pi Agent Companionを使う場合は、プロジェクトのルートでPiパッケージ`pi-vscode-sr`を導入する
   - 7.でインストールしたVSCode拡張機能（`serhioromano.vscode-pi-sr`）とPiを連携させるためのパッケージである。プロジェクトごとに実施する
   - Piの作業用ファイルは`.pi`ディレクトリに作成されるため、`.gitignore`に追記してGitの管理対象から外す

   ```powershell
   # 1. プロジェクトのルートへ移動
   Set-Location -LiteralPath '<project-root>'
   # 2. Pi Agent Companion のPiパッケージをプロジェクトへ導入
   pi install npm:pi-vscode-sr -l
   # 3. Piの作業用ファイルを .gitignore に追記
   Add-Content -LiteralPath .gitignore -Value '.pi/review-requests/', '.pi/review-results/', '.pi/tmp/', '.pi/.vscode-ready'
   # 4. プロジェクトに導入された Piパッケージを一覧表示
   pi list
   ```

   一覧に`npm:pi-vscode-sr`が表示されれば完了。

### 🔌 OpenAI互換LLMサーバとの接続を確認する

1. LLMサーバに接続でき、モデルIDが正しいことを、モデルの一覧で確認する

   ```powershell
   # 1. APIキーを画面に表示せずに入力
   $ApiKey = [Net.NetworkCredential]::new('', (Read-Host "API key" -AsSecureString)).Password
   # 2. LLMサーバから利用可能なモデルIDの一覧を取得
   (Invoke-RestMethod -Uri "http://localhost:8000/v1/models" -Headers @{ Authorization = "Bearer $ApiKey" }).data.id
   # 3. 入力したAPIキーを消去
   Remove-Variable ApiKey
   ```

   一覧に`<model-id>`に設定した値が表示されれば、接続とモデルIDは正しい。

2. 設定したコーディングエージェントで「1+1の答えだけを返してください。ファイルの編集やコマンドの実行はしないでください。」のような簡単なプロンプトを送り、応答が返ることを確認する

エラーになった場合は、以下で原因を確認する。

| エラー | 主な原因 |
| --- | --- |
| `401 Unauthorized` | APIキーが誤っている |
| `404 Not Found` | URLのパス（`/v1`の有無など）またはモデルIDが誤っている |
| 接続が拒否された | LLMサーバが起動していない、またはホスト名・ポート番号が誤っている |
| タイムアウトした | ネットワークやプロキシ、ファイアウォールで通信が遮断されている、またはLLMサーバの負荷が高い |

### 🔁 設定を反映する

9.で設定したユーザ環境変数は、設定後に起動したプログラムにだけ反映される。

1. 起動中の`codex`や`claude`、`pi`を終了し、PowerShellを開き直してから起動する
2. VSCodeの統合ターミナルや拡張機能は、VSCode起動時の環境変数を引き継ぐため、VSCodeのウィンドウをすべて閉じてから起動し直す

## 10. 重複したPATHを除去

ここまでの手順でユーザ環境変数PATHに重複して追加されたディレクトリを、順序を保ったまま除去する。

1. ユーザ環境変数PATHの重複を除去する

   ```powershell
   # ユーザ環境変数 PATH の重複を除去
   [Environment]::SetEnvironmentVariable("Path", (([Environment]::GetEnvironmentVariable("Path", "User") -split ';' | Where-Object { $_ } | Select-Object -Unique) -join ';'), "User")
   ```

2. PATHを反映するため、**PowerShellを開き直す**

## 11. 動作確認

1. インストールしたコマンドのバージョンを確認する

   ```powershell
   # インストールしたコマンドのバージョンを確認する
   git --version
   crane version
   mise --version
   node --version
   npm --version
   python --version
   pwsh --version
   code --version
   uv --version
   jq --version
   pandoc --version
   rg --version
   opencode --version
   codex --version
   claude --version
   copilot --version
   pi --version
   git-cz --version
   pnpm --version
   tsc --version
   tsx --version
   vp --version
   npm ls --global --depth=0
   ruff --version
   pre-commit --version
   pytest --version
   codespell --version
   yamllint --version
   python -m pip show graphifyy
   code --list-extensions
   ```

   すべてのコマンドでバージョンまたは一覧が表示され、「認識されません」やエラーが表示されなければ完了。
   `npm ls`と`code --list-extensions`の結果に、5.と7.でインストールしたパッケージと拡張機能がすべて含まれ、`pip show`でGraphify（`graphifyy`）の`Version:`が表示されることを確認する。
   バージョンの表示はインストールの確認であり、9.のLLMとの接続などの機能の確認ではない。

## 12. 有用なAgent Skillsをインストール

12.と13.は、プロジェクトのファイルを追加・更新する。
既存のプロジェクトで実行する場合は、事前に変更をコミットしておき、実行後に`git status`で変更内容を確認する。

Agent Skillsは、コーディングエージェントに特定の作業手順や知識を与える指示ファイルの集まりである。
skills CLIは、指定したSkillsを`.agents\skills`へ追加する。導入済みの他のSkillsは削除しないが、同じ名前のSkillは上書きする。
`graphify agents install --project`は、プロジェクトにGraphify用の設定を追加する。

1. プロジェクトのルートへ移動する。`<project-root>`は、対象プロジェクトのルートディレクトリ（`.git`があるディレクトリ）に置き換える

   ```powershell
   # プロジェクトのルートへ移動
   Set-Location -LiteralPath '<project-root>'
   ```

2. 以下の各節のSkillsを導入し、[導入したSkillsを確認する](#-導入したskillsを確認する)で確認する

### 🧠 Matt Pocock Skills

1. Matt Pocock Skillsを導入する

   ```powershell
   # Matt Pocock Skills を導入
   npx skills@latest add mattpocock/skills --agent universal --yes --skill ask-matt code-review codebase-design diagnosing-bugs domain-modeling grill-me grill-with-docs grilling handoff implement improve-codebase-architecture prototype research resolving-merge-conflicts setup-matt-pocock-skills tdd teach to-questionnaire to-spec to-tickets triage wait-what wayfinder wizard writing-great-skills
   ```

### 📊 Graphify

1. 6.でインストールしたGraphifyをプロジェクトへ導入する

   ```powershell
   # 6.でインストールした Graphify をプロジェクトへ導入
   graphify agents install --project
   ```

### 🌐 agent-browser

1. agent-browserをインストールし、agent-browserが使うブラウザを導入する

   ```powershell
   # 1. agent-browser をインストール
   npm install -g agent-browser
   # 2. agent-browser を導入
   npx agent-browser install
   ```

2. agent-browserのインストールを確認する

   ```powershell
   # agent-browser のインストールを確認
   npm ls --global agent-browser
   ```

### 💻 プログラミング系スキル

1. 言語やフレームワークごとのSkillsを導入する

   ```powershell
   # 1. React
   npx skills@latest add vercel-labs/agent-skills --agent universal --yes --skill react-best-practices
   # 2. Python
   npx skills@latest add trailofbits/skills --agent universal --yes --skill modern-python codeql insecure-defaults
   # 3. Java / Spring Boot
   npx skills@latest add github/awesome-copilot --agent universal --yes --skill java-springboot spring-boot-testing
   # 4. Ponytail; Tight coding
   npx skills@latest add DietrichGebert/ponytail --agent universal --yes --skill ponytail ponytail-review ponytail-audit
   ```

### ✅ 導入したSkillsを確認する

1. プロジェクトに導入されたSkillsを一覧表示する

   ```powershell
   # プロジェクトに導入された Skills を一覧表示
   npx skills@latest list
   ```

   `--skill`に指定したSkill名がすべて一覧にあれば完了（導入済みのSkillsも一覧に表示される）。
   skills CLIは、指定したSkill名の一部がリポジトリに存在しなくてもエラーにしないため、指定したSkill名がすべて一覧にあることを確認する。
   不足している場合はSkill名の誤りやリポジトリ側の変更を、実行前になかった、指定していないSkillsが増えている場合は`--skill`の指定漏れを確認する。

## 13. OpenSpecをプロジェクトに導入

1. OpenSpec 1.17.0をインストールする

   ```powershell
   # OpenSpec 1.17.0 をインストール
   npm install --global @fission-ai/openspec@1.17.0
   mise reshim
   openspec --version
   ```

   `openspec --version`で`1.17.0`が表示されれば完了。

2. OpenSpecをプロジェクトへ導入する
   - `openspec init`の`--force`は、旧形式のOpenSpec管理ファイルを確認なしで整理するオプションである。OpenSpecが生成したファイル以外は削除しないが、OpenSpecが生成したファイルは再生成される

   ```powershell
   # OpenSpecをプロジェクトへ導入
   Set-Location -LiteralPath '<project-root>'
   openspec init --tools agents --force --profile custom --no-animation
   openspec config set telemetry.enabled false
   ```

   プロジェクトのルートに`openspec`ディレクトリが作成されていれば完了。

## 🩺 トラブルシューティング

| 症状 | 主な原因 | 対処 |
| --- | --- | --- |
| 「認識されません」と表示され、コマンドが実行できない | インストールに失敗している、またはPATHが反映されていない | インストール時のエラーを確認する。PATHの設定後は、PowerShellを開き直す |
| PATHを変更したのに反映されない | 設定前に起動したPowerShellやVSCodeを使っている | PowerShellを開き直す。VSCodeの統合ターミナルの場合は、VSCodeを再起動する |
| wingetのインストールが失敗する | ネットワークの問題、またはwingetのソースが古い | `winget source update`を実行してから、2.を再実行する |
| `npm`などで「スクリプトの実行が無効になっている」と表示される | PowerShellの実行ポリシーで`.ps1`の実行が制限されている | `npm.cmd`のように`.cmd`を付けて実行する。実行ポリシーを変える場合は、組織の規程を確認したうえで`Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process`（現在のPowerShellにだけ適用）を使う |
| npmパッケージのインストールが失敗する | ネットワークやプロキシの問題、Node.jsのバージョン違い | `node --version`が`v24.x.x`であることを確認し、エラーメッセージの`npm error`の行を確認する |
| pipパッケージのインストールが失敗する | ネットワークやプロキシの問題、Pythonのバージョン違い | `python --version`が`Python 3.14.x`であることを確認し、エラーメッセージを確認する |
| VSCode拡張機能のインストールが失敗する | `code`が認識されていない、またはネットワークの問題 | `code --version`を確認し、7.を再実行する |
| `settings.json`や`config.toml`、`models.json`で構文エラーになる | `,`や括弧、引用符の過不足、同じキーの重複 | VSCodeで開き、赤い波線の箇所を修正する |
| LLMサーバに接続できない | URL、APIキー、モデルIDの誤り、またはサーバの停止 | [OpenAI互換LLMサーバとの接続を確認する](#-openai互換llmサーバとの接続を確認する)の表を参照する |
| Skillsが想定より多くインストールされる | `--skill`を付けずに`--yes`で実行した | `--skill`を付けたコマンドで実行したか確認する。不要なSkillsは`npx skills@latest remove <Skill名>`で削除する |

## 🔖 参考文献

- [Documentation for Visual Studio Code](https://code.visualstudio.com/docs)
- [Git for Windows](https://gitforwindows.org/)
- [PowerShell とは - PowerShell | Microsoft Learn](https://learn.microsoft.com/ja-jp/powershell/scripting/overview?view=powershell-7.6)
- [uv](https://docs.astral.sh/uv/)
- [jqlang/jq: Command-line JSON processor](https://github.com/jqlang/jq)
- [Pandoc - index](https://pandoc.org/)
- [BurntSushi/ripgrep: ripgrep recursively searches directories for a regex pattern while respecting your gitignore](https://github.com/burntsushi/ripgrep)
- [GitHub Copilot ドキュメント - GitHubドキュメント](https://docs.github.com/ja/copilot)
- [Advanced configuration - Codex](https://developers.openai.com/codex/config-advanced)
- [Connect Claude Code to an LLM gateway - Claude Code](https://code.claude.com/docs/en/llm-gateway-connect)
- [Zoo Code Docs | Zoo Code Documentation](https://docs.zoocode.dev/)
- [Pi](https://pi.dev/)
- [Models - Pi](https://docs.pi.dev/latest/models)
- [Fission-AI/OpenSpec: Spec-driven development (SDD) for AI coding assistants.](https://github.com/Fission-AI/OpenSpec)
- [mattpocock/skills: Skills for Real Engineers. Straight from my .agents directory.](https://github.com/mattpocock/skills)
- [Graphify-Labs/graphify: Turn any codebase, with its docs, SQL schemas, configs, and PDFs, into a queryable knowledge graph. A /graphify skill for Claude Code, Cursor, Codex, and Gemini CLI: local deterministic AST parsing, every edge explained, no vector store.](https://github.com/Graphify-Labs/graphify)
- [vLLM](https://docs.vllm.ai/en/latest/)
- [about_Telemetry - PowerShell | Microsoft Learn](https://learn.microsoft.com/ja-jp/powershell/module/microsoft.powershell.core/about/about_telemetry)
- [Data usage - Claude Code](https://docs.claude.com/en/docs/claude-code/data-usage)
- [vercel-labs/skills](https://github.com/vercel-labs/skills)
- [Vite+](https://viteplus.dev/guide)
- [pnpm](https://pnpm.io/)
- [Ruff](https://docs.astral.sh/ruff/)
- [pre-commit](https://pre-commit.com/)
