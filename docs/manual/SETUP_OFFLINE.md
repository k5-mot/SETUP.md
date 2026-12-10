<!-- markdownlint-disable MD013 MD033 -->

# 🔒 Windows閉域環境セットアップ 2026年度版

## 📝 概要

インターネットに接続できない閉域環境において、
Windows 11上に、PowerShell 7、VSCode、Python/Node.js、コーディングエージェント、OpenSpecなどの開発環境を構築する手順書である。
開域側のWindows PCで資材をダウンロードしてzipにまとめ、外部媒体などで閉域側のWindows PCへ搬入してからインストールする。

| 手順 | 実施する場面 |
| --- | --- |
| 0. | 開域側PCで、資材を作成するたびに実施する |
| 1.～8.、10.、11. | 閉域側PCごとに1回実施する（基本環境の構築） |
| 9. | ローカルLLMを使う場合に、利用するコーディングエージェントの分だけ実施する |
| 12.、13. | プロジェクトごとに、プロジェクトのルートで実施する |

作業の流れは以下のとおりである。

```mermaid
flowchart TD
    subgraph Online["開域側PC"]
        A["0-1～0-4<br/>資材のダウンロード"] --> B["0-5<br/>zipの作成"]
    end
    B --> C["組織の規程に従って資材を搬入"]
    subgraph Offline["閉域側PC"]
        D["1.～10.<br/>開発環境の構築"] --> E["11.<br/>動作確認"]
        E --> F["12.～13.<br/>プロジェクトへの導入"]
    end
    C --> D
```

資材は以下の構成のzip（`offline-dist-<日付>.zip`。`<日付>`はzipの作成日で、例えば`offline-dist-20261208.zip`）にまとめる。

```text
offline-dist/
├─ tools/                  # Git、PowerShell、VSCode、Python、Node.js、uv、jq、Pandoc、ripgrep
├─ npm/                    # npmキャッシュとnpmパッケージ一覧
├─ pip/                    # wheel（ビルド済みのPythonパッケージ）とpipパッケージ一覧
├─ vsix/                   # VSIX（VSCode拡張機能のパッケージ）とインストール順序
└─ skills/                 # Agent Skillsのリポジトリと導入するSkill一覧
```

## 📑 目次

- [📝 概要](#-概要)
- [✅ 前提条件](#-前提条件)
- [🧰 インストールするツール](#-インストールするツール)
- [0. 開域側PCで資材をダウンロードする](#0-開域側pcで資材をダウンロードする)
  - [0-1 開発ツールをダウンロードする](#0-1-開発ツールをダウンロードする)
  - [0-2 npmパッケージをダウンロードする](#0-2-npmパッケージをダウンロードする)
  - [0-3 pipパッケージをダウンロードする](#0-3-pipパッケージをダウンロードする)
  - [0-4 VSCode拡張機能をダウンロードする](#0-4-vscode拡張機能をダウンロードする)
  - [0-5 資材をzipにまとめて搬出する](#0-5-資材をzipにまとめて搬出する)
- [1. テレメトリーを無効化する](#1-テレメトリーを無効化する)
- [2. 資材を展開する](#2-資材を展開する)
- [3. 開発ツールをインストールする](#3-開発ツールをインストールする)
- [4. Python/Node.jsをインストールする](#4-pythonnodejsをインストールする)
- [5. npmパッケージをインストール](#5-npmパッケージをインストール)
- [6. pipパッケージをインストール](#6-pipパッケージをインストール)
- [7. VSCode 拡張機能をインストールする](#7-vscode-拡張機能をインストールする)
- [8. VSCode の設定を追加する](#8-vscode-の設定を追加する)
- [9. コーディングエージェントにローカルLLMを設定する](#9-コーディングエージェントにローカルllmを設定する)
  - [💙 GitHub Copilotで使う場合](#-github-copilotで使う場合)
  - [💚 Codexで使う場合](#-codexで使う場合)
  - [🧡 Claude Codeで使う場合](#-claude-codeで使う場合)
  - [💜 Zoo Codeで使う場合](#-zoo-codeで使う場合)
  - [🤍 Piで使う場合](#-piで使う場合)
  - [🔌 LLMサーバとの接続を確認する](#-llmサーバとの接続を確認する)
  - [🔁 設定を反映する](#-設定を反映する)
- [10. 重複したPATHを除去](#10-重複したpathを除去)
- [11. 動作確認](#11-動作確認)
- [12. 有用なAgent Skillsをインストール](#12-有用なagent-skillsをインストール)
- [13. OpenSpecをプロジェクトに導入](#13-openspecをプロジェクトに導入)
- [🩺 トラブルシューティング](#-トラブルシューティング)
- [🔖 参考文献](#-参考文献)

## ✅ 前提条件

- 開域側PC: インターネットに接続でき、別紙A「Windows開発環境セットアップ」の手順で環境を構築済みのWindows（x64）PCであること
  - 0.では、開域側PCの`npm`と`python`を使う
- 閉域側PC: 開域側PCと同じアーキテクチャ（Windows x64）のPCであること
- 両PCとも、一般ユーザ権限のPowerShellで実行できること（管理者権限は不要）
- 両PCとも、`tar`コマンドが利用できること（Windows 10 1803以降は標準で利用できる）
- 資材zipを、組織の持ち込み規程に従って外部媒体などで搬入できること
- ローカルLLMを使う場合は、閉域内でOpenAI互換APIを提供するLLMサーバ（vLLMなど）が起動していること

本書では、0.を開域側PCで、1.以降を閉域側PCで実行する。

## 🧰 インストールするツール

以下は閉域側PCにインストールするツールである。開域側PCのセットアップは、別紙Aを参照する。

- **基本ツール（手順 3）**
  - [Git](https://gitforwindows.org/)：ソースコードのバージョン管理
  - [PowerShell 7](https://learn.microsoft.com/ja-jp/powershell/scripting/install/installing-powershell-on-windows)：コマンド実行・作業自動化
  - [VSCode](https://code.visualstudio.com/)：ソースコード編集
  - [uv](https://docs.astral.sh/uv/)：Pythonのパッケージ・環境管理
  - [jq](https://jqlang.org/)：JSONデータの処理
  - [Pandoc](https://pandoc.org/)：ドキュメント形式の変換
  - [ripgrep](https://github.com/BurntSushi/ripgrep)：ファイル内の高速検索
- **実行環境（手順 4）**
  - [Python 3.14](https://www.python.org/downloads/)
  - [Node.js 24](https://nodejs.org/en/download)
- **npmパッケージ（手順 5、13）**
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
  - [`skills`](https://github.com/vercel-labs/skills)：Agent Skillsの導入・管理（Skills CLI）
  - [OpenSpec 1.17.0](https://github.com/Fission-AI/OpenSpec)（`@fission-ai/openspec`）：仕様駆動開発の支援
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
  - [`openai.codex-audio`](https://marketplace.visualstudio.com/items?itemName=openai.codex-audio)
  - [`openai.chatgpt`](https://marketplace.visualstudio.com/items?itemName=openai.chatgpt)
  - [`sst-dev.opencode-v2`](https://marketplace.visualstudio.com/items?itemName=sst-dev.opencode-v2)
  - [`serhioromano.vscode-pi-sr`](https://marketplace.visualstudio.com/items?itemName=serhioromano.vscode-pi-sr)
  - [`ms-vscode-remote.remote-wsl`](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-wsl)
  - [`ms-vscode-remote.remote-containers`](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
  - [`ms-vscode-remote.remote-ssh`](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-ssh)
  - [`ms-vscode.remote-server`](https://marketplace.visualstudio.com/items?itemName=ms-vscode.remote-server)
  - [`ms-vscode-remote.vscode-remote-extensionpack`](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.vscode-remote-extensionpack)
  - [`ms-python.debugpy`](https://marketplace.visualstudio.com/items?itemName=ms-python.debugpy)
  - [`ms-python.vscode-python-envs`](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-python-envs)
  - [`ms-python.vscode-pylance`](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance)
  - [`ms-python.python`](https://marketplace.visualstudio.com/items?itemName=ms-python.python)
  - [`charliermarsh.ruff`](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff)
  - [`DavidAnson.vscode-markdownlint`](https://marketplace.visualstudio.com/items?itemName=DavidAnson.vscode-markdownlint)
  - [`bierner.markdown-mermaid`](https://marketplace.visualstudio.com/items?itemName=bierner.markdown-mermaid)
  - [`redhat.vscode-yaml`](https://marketplace.visualstudio.com/items?itemName=redhat.vscode-yaml)
  - [`tamasfe.even-better-toml`](https://marketplace.visualstudio.com/items?itemName=tamasfe.even-better-toml)
- **Agent Skills（手順 12）**
  - [Matt Pocock Skills](https://github.com/mattpocock/skills)
  - [Graphify](https://github.com/Graphify-Labs/graphify)
  - [React](https://github.com/vercel-labs/agent-skills)
  - [Python](https://github.com/trailofbits/skills)
  - [Java / Spring Boot](https://github.com/github/awesome-copilot)
  - [Ponytail関連のSkills](https://github.com/DietrichGebert/ponytail)

## 0. 開域側PCで資材をダウンロードする

0-1から0-5までは、**同一のPowerShellセッション**（起動してから閉じるまでの、1つのPowerShellのウィンドウ）で順に実行する。
0-1で定義した変数や関数を0-2以降で使うため、同じウィンドウで続けて実行する必要がある。
途中でセッションを閉じた場合は、0-1から再実行する。

- 各コードブロックは、ブロック全体をコピーして実行する。内部の関数や変数を編集する必要はない
- ダウンロードには数分から数十分かかる場合がある。プロンプト（`PS C:\...>`）が表示されるまで待つ
- 正常に終了すると、`Downloaded: ...`や`Verified: ...`が表示され、赤字のエラーが表示されずにプロンプトに戻る
- セッションを閉じずにエラーで止まった場合は、原因（通信エラーなど）を解消してから、止まったコードブロックを再実行する

### 0-1 開発ツールをダウンロードする

共通設定を行い、閉域側PCの3.と4.でインストールする開発ツール（Git、PowerShell 7、VSCode、uv、jq、Pandoc、ripgrep）とPython/Node.jsの配布物をダウンロードする。
資材は`$env:USERPROFILE\Downloads\offline-dist`に、作業用のファイルは`$env:USERPROFILE\Downloads\offline-dist-work`に作成し、0-5でzipにまとめた後に削除する。
閉域側でユーザインストールするため、Pythonはpython.orgのインストーラを、Node.jsはnodejs.orgのzipをダウンロードする（Node.jsのMSIは管理者権限が必要なため）。
Git、Pandoc、Pythonのインストーラは配布元がチェックサムファイルを公開していないため、HTTPSでのダウンロードのみとする。それ以外は配布元のチェックサムで検証する。
チェックサムは、ファイルが破損・改ざんされていないかを確かめるための値であり、本書ではSHA256というハッシュ関数で計算した値を使う。
0-2、0-3では、別紙Aで構築済みの`npm`と`python`を使う。

1. 共通設定を行い、開発ツールとPython/Node.jsの配布物をダウンロードして検証する

   ```powershell
   # 1. エラー時に中断し、Windows PowerShell 5.1でのダウンロード速度低下とTLSエラーを防ぐ
   $ErrorActionPreference = "Stop"
   $ProgressPreference = "SilentlyContinue"
   [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

   # 2. 資材の出力先と作業ディレクトリを設定（権限の制約で $env:TEMP を使えない環境があるため、ダウンロードフォルダ配下を使う）
   $Dist = Join-Path $env:USERPROFILE "Downloads\offline-dist"
   $Work = Join-Path $env:USERPROFILE "Downloads\offline-dist-work"
   $ToolsDir = Join-Path $Dist "tools"
   $NpmDir = Join-Path $Dist "npm"
   $PipDir = Join-Path $Dist "pip"
   $VsixDir = Join-Path $Dist "vsix"
   $SkillsDir = Join-Path $Dist "skills"

   # 3. ディレクトリを作成
   foreach ($Dir in @($Dist, $Work, $ToolsDir, $NpmDir, $PipDir, $VsixDir, $SkillsDir)) {
       New-Item -ItemType Directory -Path $Dir -Force | Out-Null
   }

   # 4. GitHub APIを使わず、releases/latest のリダイレクト先から最新タグを取得する関数
   function Get-GitHubLatestTag {
       param([Parameter(Mandatory)][string]$Repo)
       $Request = [Net.HttpWebRequest]::Create("https://github.com/$Repo/releases/latest")
       $Request.Method = "HEAD"
       $Request.AllowAutoRedirect = $false
       $Response = $Request.GetResponse()
       try {
           $Location = $Response.Headers["Location"]
       }
       finally {
           $Response.Close()
       }
       if (-not $Location) {
           throw "Failed to resolve latest release: $Repo"
       }
       ($Location -split '/')[-1]
   }

   # 5. ダウンロードしたファイルを配布元のチェックサムファイルで検証する関数
   function Test-FileChecksum {
       param(
           [Parameter(Mandatory)][string]$File,
           [Parameter(Mandatory)][string]$ChecksumUrl
       )
       $SumFile = Join-Path $Work ([IO.Path]::GetRandomFileName())
       Invoke-WebRequest -Uri $ChecksumUrl -OutFile $SumFile -UseBasicParsing
       $FileName = Split-Path $File -Leaf
       $Lines = @(Get-Content -LiteralPath $SumFile | Where-Object { $_ -match '[0-9a-fA-F]{64}' })
       Remove-Item -LiteralPath $SumFile -Force

       # 「<hash>  <file>」形式はファイル名で、ハッシュ単体の形式はその1行で照合する。
       $Line = $Lines | Where-Object { $_ -match "(^|[\s*/])$([regex]::Escape($FileName))\s*$" } | Select-Object -First 1
       if (-not $Line -and $Lines.Count -eq 1) {
           $Line = $Lines[0]
       }
       if (-not $Line) {
           throw "Checksum entry not found: $FileName"
       }
       $Expected = [regex]::Match($Line, '[0-9a-fA-F]{64}').Value.ToUpperInvariant()
       $Actual = (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash
       if ($Actual -ne $Expected) {
           throw "SHA256 mismatch: $FileName"
       }
       Write-Host "Verified: $FileName"
   }

   # 6. GitHub Releasesから資材をダウンロードし、チェックサムがあれば検証する関数
   function Save-GitHubReleaseAsset {
       param(
           [Parameter(Mandatory)][string]$Repo,
           [Parameter(Mandatory)][string]$Tag,
           [Parameter(Mandatory)][string]$FileName,
           [string]$ChecksumFile
       )
       $BaseUrl = "https://github.com/$Repo/releases/download/$Tag"
       $OutFile = Join-Path $ToolsDir $FileName
       Invoke-WebRequest -Uri "$BaseUrl/$FileName" -OutFile $OutFile -UseBasicParsing
       Write-Host "Downloaded: $Repo $Tag $FileName"
       if ($ChecksumFile) {
           Test-FileChecksum -File $OutFile -ChecksumUrl "$BaseUrl/$ChecksumFile"
       }
   }

   # 7. GitHub Releasesで配布されているツールを列挙（タグからファイル名とチェックサムファイル名を決める）
   $Assets = @(
       @{
           Repo     = 'git-for-windows/git'
           File     = { param($Tag)
               # v2.x.y.windows.1 は Git-2.x.y-64-bit.exe、windows.N（N>1）は Git-2.x.y.N-64-bit.exe になる。
               if ($Tag -notmatch '^v(?<Version>[\d.]+)\.windows\.(?<Rev>\d+)$') { throw "Unexpected tag: $Tag" }
               $Version = if ($Matches.Rev -eq '1') { $Matches.Version } else { "$($Matches.Version).$($Matches.Rev)" }
               "Git-$Version-64-bit.exe"
           }
           Checksum = { param($Tag, $File) $null }
       }
       @{
           Repo     = 'PowerShell/PowerShell'
           File     = { param($Tag) "PowerShell-$($Tag.TrimStart('v'))-win-x64.zip" }
           Checksum = { param($Tag, $File) 'hashes.sha256' }
       }
       @{
           Repo     = 'astral-sh/uv'
           File     = { param($Tag) 'uv-x86_64-pc-windows-msvc.zip' }
           Checksum = { param($Tag, $File) "$File.sha256" }
       }
       @{
           Repo     = 'jqlang/jq'
           File     = { param($Tag) 'jq-windows-amd64.exe' }
           Checksum = { param($Tag, $File) 'sha256sum.txt' }
       }
       @{
           Repo     = 'jgm/pandoc'
           File     = { param($Tag) "pandoc-$Tag-windows-x86_64.msi" }
           Checksum = { param($Tag, $File) $null }
       }
       @{
           Repo     = 'BurntSushi/ripgrep'
           File     = { param($Tag) "ripgrep-$Tag-x86_64-pc-windows-msvc.zip" }
           Checksum = { param($Tag, $File) "$File.sha256" }
       }
   )

   # 8. 最新リリースをダウンロードして検証
   foreach ($Asset in $Assets) {
       $Tag = Get-GitHubLatestTag -Repo $Asset.Repo
       $File = & $Asset.File $Tag
       Save-GitHubReleaseAsset `
           -Repo $Asset.Repo `
           -Tag $Tag `
           -FileName $File `
           -ChecksumFile (& $Asset.Checksum $Tag $File)
   }

   # 9. VSCode（ユーザインストーラ版）をダウンロードし、更新APIが返すSHA256で検証
   $VSCodeRelease = Invoke-RestMethod -Uri "https://update.code.visualstudio.com/api/update/win32-x64-user/stable/latest"
   $VSCodeSetup = Join-Path $ToolsDir "VSCodeUserSetup-x64-$($VSCodeRelease.productVersion).exe"
   Invoke-WebRequest -Uri $VSCodeRelease.url -OutFile $VSCodeSetup -UseBasicParsing
   if ((Get-FileHash -LiteralPath $VSCodeSetup -Algorithm SHA256).Hash -ne $VSCodeRelease.sha256hash.ToUpperInvariant()) {
       throw "SHA256 mismatch: VSCode"
   }
   Write-Host "Verified: $(Split-Path $VSCodeSetup -Leaf)"

   # 10. インストーラが公開されている最新の Python 3.14.x を判定し、インストーラをダウンロード
   $PythonVersions = (Invoke-WebRequest -Uri "https://www.python.org/ftp/python/" -UseBasicParsing).Links.href |
       Where-Object { $_ -match '^3\.14\.\d+/$' } |
       ForEach-Object { [version]$_.TrimEnd('/') } |
       Sort-Object -Descending
   $PythonVersion = $null
   foreach ($Version in $PythonVersions) {
       try {
           Invoke-WebRequest -Uri "https://www.python.org/ftp/python/$Version/python-$Version-amd64.exe" -Method Head -UseBasicParsing | Out-Null
           $PythonVersion = "$Version"
           break
       }
       catch {
           # プレリリースのみのディレクトリにはインストーラがないため、次のバージョンを確認する。
       }
   }
   if (-not $PythonVersion) {
       throw "Python 3.14 installer not found."
   }
   Invoke-WebRequest -Uri "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-amd64.exe" -OutFile (Join-Path $ToolsDir "python-$PythonVersion-amd64.exe") -UseBasicParsing

   # 11. Node.js 24 の最新版を SHASUMS256.txt から判定し、zip をダウンロードして検証
   $NodeBaseUrl = "https://nodejs.org/dist/latest-v24.x"
   $NodeZipName = [regex]::Match((Invoke-WebRequest -Uri "$NodeBaseUrl/SHASUMS256.txt" -UseBasicParsing).Content, 'node-v[\d.]+-win-x64\.zip').Value
   Invoke-WebRequest -Uri "$NodeBaseUrl/$NodeZipName" -OutFile (Join-Path $ToolsDir $NodeZipName) -UseBasicParsing
   Test-FileChecksum -File (Join-Path $ToolsDir $NodeZipName) -ChecksumUrl "$NodeBaseUrl/SHASUMS256.txt"
   ```

### 0-2 npmパッケージをダウンロードする

依存パッケージを含めてnpmキャッシュへ保存し、閉域側で`npm install --offline`できるようにする。
プラットフォーム別のバイナリを含むパッケージがあるため、閉域側と同じWindows x64のPCで実行する。

1. npmパッケージを依存パッケージごとnpmキャッシュへ保存し、12.でskills CLIから導入するAgent Skillsのリポジトリもダウンロードする

   ```powershell
   # 1. 閉域側の5.でまとめてインストールする npm パッケージを列挙（skills は12.で使う）
   $NpmPackages = @(
       '@opencode/cli'
       '@openai/codex'
       '@anthropic-ai/claude-code'
       '@github/copilot'
       '@earendil-works/pi-coding-agent'
       'git-cz'
       'markdownlint-cli2'
       'pnpm'
       'typescript'
       'tsx'
       'vite-plus'
       'skills'
   )

   # 2. 依存パッケージごとnpmキャッシュへ保存（OpenSpecは13.で使うため 1.17.0 に固定して保存。pi-vscode-sr は9.で使う）
   #    キャッシュへの保存が目的のため、インストール後のスクリプトは実行しない（pi-vscode-sr の postinstall は Windows で失敗する）
   npm install --global --ignore-scripts --prefix (Join-Path $Work "npm-prefix") --cache (Join-Path $NpmDir "npm-cache") @NpmPackages "@fission-ai/openspec@1.17.0" "pi-vscode-sr"
   if ($LASTEXITCODE -ne 0) {
       throw "Failed to download npm packages."
   }

   # 3. パッケージ一覧を保存
   $NpmPackages | Set-Content -LiteralPath (Join-Path $NpmDir "npm-packages.txt") -Encoding UTF8

   # 4. 導入するSkillのリポジトリとSkill名を列挙し、閉域側で使うため保存
   $SkillSources = @(
       @{ Repo = 'mattpocock/skills'; Skills = @('ask-matt', 'code-review', 'codebase-design', 'diagnosing-bugs', 'domain-modeling', 'grill-me', 'grill-with-docs', 'grilling', 'handoff', 'implement', 'improve-codebase-architecture', 'prototype', 'research', 'resolving-merge-conflicts', 'setup-matt-pocock-skills', 'tdd', 'teach', 'to-questionnaire', 'to-spec', 'to-tickets', 'triage', 'wait-what', 'wayfinder', 'wizard', 'writing-great-skills') }
       @{ Repo = 'vercel-labs/agent-skills'; Skills = @('react-best-practices') }
       @{ Repo = 'trailofbits/skills'; Skills = @('modern-python', 'codeql', 'insecure-defaults') }
       @{ Repo = 'github/awesome-copilot'; Skills = @('java-springboot', 'spring-boot-testing') }
       @{ Repo = 'DietrichGebert/ponytail'; Skills = @('ponytail', 'ponytail-review', 'ponytail-audit') }
   )
   $SkillSources | ConvertTo-Json -Depth 3 |
       Set-Content -LiteralPath (Join-Path $SkillsDir "skills.json") -Encoding UTF8

   # 5. 各リポジトリのデフォルトブランチをzipでダウンロード
   foreach ($Source in $SkillSources) {
       $FileName = ($Source.Repo -replace '/', '__') + ".zip"
       Invoke-WebRequest `
           -Uri "https://github.com/$($Source.Repo)/archive/HEAD.zip" `
           -OutFile (Join-Path $SkillsDir $FileName) `
           -UseBasicParsing
   }
   ```

### 0-3 pipパッケージをダウンロードする

閉域側と同じPython 3.14・Windows x64向けに、依存パッケージを含めたwheelをダウンロードし、閉域側で`pip install --no-index`できるようにする。
開域側のPythonのバージョンに関係なく閉域側向けのwheelを取得するよう、対象のプラットフォームとバージョンを指定する。
閉域側でビルドが発生しないよう、`--only-binary=:all:`でwheelのみを対象とする（wheelが配布されていないパッケージはここでエラーになる）。

1. pipパッケージを、依存パッケージを含めたwheelとしてダウンロードする

   ```powershell
   # 1. 閉域側の6.でまとめてインストールする pip パッケージを列挙
   $PipPackages = @(
       'ruff'
       'pre-commit'
       'pytest'
       'codespell'
       'yamllint'
       'graphifyy'
   )

   # 2. 依存パッケージを含めたwheelをダウンロード
   python -m pip download @PipPackages --only-binary=:all: --platform win_amd64 --python-version 3.14 --implementation cp --dest (Join-Path $PipDir "wheels")
   if ($LASTEXITCODE -ne 0) {
       throw "Failed to download wheels."
   }

   # 3. パッケージ一覧を保存
   $PipPackages | Set-Content -LiteralPath (Join-Path $PipDir "pip-packages.txt") -Encoding UTF8
   ```

### 0-4 VSCode拡張機能をダウンロードする

1. Visual Studio Marketplaceから、各拡張機能の最新の安定版VSIXをダウンロードする

   ```powershell
   # 1. VSCode 拡張機能を列挙（閉域側でこの順にインストールする。拡張機能パックや同梱先の拡張機能は、同梱される拡張機能の後に置く）
   $ExtensionIds = @(
       'GitHub.copilot'
       'GitHub.copilot-chat'
       'ZooCodeOrganization.zoo-code'
       'anthropic.claude-code'
       'openai.codex-audio'
       'openai.chatgpt'
       'sst-dev.opencode-v2'
       'serhioromano.vscode-pi-sr'
       'ms-vscode-remote.remote-wsl'
       'ms-vscode-remote.remote-containers'
       'ms-vscode-remote.remote-ssh'
       'ms-vscode.remote-server'
       'ms-vscode-remote.vscode-remote-extensionpack'
       'ms-python.debugpy'
       'ms-python.vscode-python-envs'
       'ms-python.vscode-pylance'
       'ms-python.python'
       'charliermarsh.ruff'
       'DavidAnson.vscode-markdownlint'
       'bierner.markdown-mermaid'
       'redhat.vscode-yaml'
       'tamasfe.even-better-toml'
   )

   # 2. 安定版かつWindows x64対応のVSIXをダウンロード
   $VsixFiles = foreach ($ExtensionId in $ExtensionIds) {
       $Body = @{
           filters = @(@{
               criteria = @(@{ filterType = 7; value = $ExtensionId })
               pageSize = 1
           })
           # IncludeVersions | IncludeFiles | IncludeVersionProperties | IncludeAssetUri
           flags = 147
       } | ConvertTo-Json -Depth 5

       $Response = Invoke-RestMethod `
           -Method Post `
           -Uri "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery" `
           -ContentType "application/json" `
           -Headers @{ Accept = "application/json;api-version=3.0-preview.1" } `
           -Body $Body
       $Extension = $Response.results[0].extensions | Select-Object -First 1
       if (-not $Extension) {
           throw "Extension not found: $ExtensionId"
       }

       # プレリリース版と他プラットフォーム向けを除外し、最新版を選ぶ。
       $Version = $Extension.versions | Where-Object {
           ($null -eq $_.targetPlatform -or $_.targetPlatform -eq 'win32-x64') -and
           -not ($_.properties | Where-Object { $_.key -eq 'Microsoft.VisualStudio.Code.PreRelease' -and $_.value -eq 'true' })
       } | Select-Object -First 1

       $Source = ($Version.files | Where-Object { $_.assetType -eq 'Microsoft.VisualStudio.Services.VSIXPackage' }).source
       $FileName = "$ExtensionId-$($Version.version).vsix"
       Invoke-WebRequest -Uri $Source -OutFile (Join-Path $VsixDir $FileName) -UseBasicParsing
       Write-Host "Downloaded: $FileName"
       $FileName
   }

   # 3. インストール順序を保存
   $VsixFiles | Set-Content -LiteralPath (Join-Path $VsixDir "extensions.txt") -Encoding UTF8
   ```

### 0-5 資材をzipにまとめて搬出する

1. 資材をzipにまとめる

   ```powershell
   # 1. 資材をzipにまとめる（Compress-Archiveの2GB制限を避けるため tar を使い、エクスプローラーでも展開できるよう「.」ではなくフォルダ名を指定する）
   $ZipFile = Join-Path $HOME ("offline-dist-{0:yyyyMMdd}.zip" -f (Get-Date))
   tar -a -c -f $ZipFile -C $Dist @((Get-ChildItem -LiteralPath $Dist).Name)
   if ($LASTEXITCODE -ne 0) {
       throw "Failed to create $ZipFile"
   }

   # 2. 資材ディレクトリと作業ディレクトリを削除
   Remove-Item -LiteralPath $Dist, $Work -Recurse -Force -ErrorAction SilentlyContinue

   # 3. zipのパスとサイズを確認
   Get-Item -LiteralPath $ZipFile | Select-Object FullName, @{ Name = "SizeMB"; Expression = { [math]::Round($_.Length / 1MB) } }
   ```

   `FullName`にzipのパスが、`SizeMB`にサイズが表示されれば完了。

2. `$HOME\offline-dist-<日付>.zip`を、組織の持ち込み規程（ウイルススキャンなど）に従って外部媒体へコピーし、閉域側PCへ搬入する

## 1. テレメトリーを無効化する

各ツールが利用状況を外部へ送信しないよう、最初にテレメトリー無効化用の環境変数をユーザ環境変数に設定する。
ここからは閉域側PCで実行する。

1. テレメトリー無効化用の環境変数を、ユーザ環境変数に設定する

   ```powershell
   # 1. 共通の DO_NOT_TRACK 規約（OpenSpec、skills CLI、Claude Code など）
   [Environment]::SetEnvironmentVariable("DO_NOT_TRACK", "1", "User")
   # 2. OpenSpec
   [Environment]::SetEnvironmentVariable("OPENSPEC_TELEMETRY", "0", "User")
   # 3. skills CLI / Claude Code
   [Environment]::SetEnvironmentVariable("DISABLE_TELEMETRY", "1", "User")
   # 4. Claude Code（エラー報告と、自動更新などの必須でない通信を無効化）
   [Environment]::SetEnvironmentVariable("DISABLE_ERROR_REPORTING", "1", "User")
   [Environment]::SetEnvironmentVariable("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "1", "User")
   # 5. PowerShell 7（pwsh 起動前に設定されている必要がある）
   [Environment]::SetEnvironmentVariable("POWERSHELL_TELEMETRY_OPTOUT", "1", "User")
   ```

2. **PowerShellを開き直す**

## 2. 資材を展開する

以降の各手順は、PowerShellを開き直しても続きから実行できる。

1. 搬入した`offline-dist-<日付>.zip`を`$HOME`へコピーする
2. 資材を展開する

   ```powershell
   # 最新の資材zipを $HOME\offline-dist へ展開
   $ZipFile = Get-ChildItem -LiteralPath $HOME -Filter "offline-dist-*.zip" | Sort-Object Name -Descending | Select-Object -First 1
   Remove-Item -LiteralPath "$HOME\offline-dist" -Recurse -Force -ErrorAction SilentlyContinue
   New-Item -ItemType Directory -Path "$HOME\offline-dist" -Force | Out-Null
   tar -xf $ZipFile.FullName -C "$HOME\offline-dist"
   # 展開されたディレクトリを確認
   Get-ChildItem -LiteralPath "$HOME\offline-dist" -Name
   ```

   `npm`、`pip`、`skills`、`tools`、`vsix`の5つが表示されれば完了。

## 3. 開発ツールをインストールする

0-1でダウンロードした配布物から、Git、PowerShell 7、VSCode、uv、jq、Pandoc、ripgrepをユーザ権限でインストールする。
Python/Node.jsは4.でインストールする。
インストーラは、サイレントインストール（画面操作なしでのインストール）で実行する。

1. 開発ツールをインストールし、ユーザ環境変数PATHに追加する

   ```powershell
   # 1. 資材の場所と作業ディレクトリを設定し、インストール先ディレクトリを作成
   $Tools = "$HOME\offline-dist\tools"
   $Work = Join-Path $env:USERPROFILE "Downloads\offline-setup"
   New-Item -ItemType Directory -Path "$HOME\.local\bin", "$HOME\.local\opt\pwsh", $Work -Force | Out-Null

   # 2. 単体の実行ファイルで動くツールを展開し、$HOME\.local\bin へ配置
   foreach ($Filter in "uv-x86_64-pc-windows-msvc.zip", "ripgrep-*-x86_64-pc-windows-msvc.zip") {
       tar -xf (Get-ChildItem -LiteralPath $Tools -Filter $Filter | Select-Object -First 1).FullName -C $Work
   }
   Get-ChildItem -LiteralPath $Work -Recurse -Include "uv.exe", "uvx.exe", "uvw.exe", "rg.exe" |
       Copy-Item -Destination "$HOME\.local\bin" -Force
   Copy-Item -LiteralPath "$Tools\jq-windows-amd64.exe" -Destination "$HOME\.local\bin\jq.exe" -Force

   # 3. PowerShell 7 をディレクトリごと配置
   tar -xf (Get-ChildItem -LiteralPath $Tools -Filter "PowerShell-*-win-x64.zip" | Select-Object -First 1).FullName -C "$HOME\.local\opt\pwsh"

   # 4. Git、VSCode、Pandoc をユーザ権限でサイレントインストール
   Start-Process -Wait -FilePath (Get-ChildItem -LiteralPath $Tools -Filter "Git-*-64-bit.exe" | Select-Object -First 1).FullName -ArgumentList "/VERYSILENT", "/NORESTART", "/NOCANCEL", "/SP-", "/CURRENTUSER"
   Start-Process -Wait -FilePath (Get-ChildItem -LiteralPath $Tools -Filter "VSCodeUserSetup-x64-*.exe" | Select-Object -First 1).FullName -ArgumentList "/VERYSILENT", "/NORESTART", "/MERGETASKS=!runcode,addtopath"
   Start-Process -Wait -FilePath "msiexec.exe" -ArgumentList "/i", "`"$((Get-ChildItem -LiteralPath $Tools -Filter "pandoc-*-windows-x86_64.msi" | Select-Object -First 1).FullName)`"", "/qn"

   # 5. ユーザ環境変数 PATH に追加
   [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$HOME\.local\bin;$HOME\.local\opt\pwsh;$env:LOCALAPPDATA\Programs\Git\cmd;$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin;$env:LOCALAPPDATA\Pandoc", "User")
   ```

2. ここまでに設定したPATHを反映するため、**PowerShellを開き直す**
3. 開き直したPowerShellで、インストールしたツールを確認する

   ```powershell
   # 3.でインストールした主なツールのバージョンを確認
   git --version
   code --version
   pandoc --version
   ```

   各ツールのバージョンが表示されれば完了。「認識されません」と表示された場合は、次の手順へ進まない。

## 4. Python/Node.jsをインストールする

1. 0-1でダウンロードした配布物から、Python/Node.jsをユーザ権限でインストールする

   ```powershell
   # 1. Python をユーザ権限でサイレントインストール（ユーザ環境変数 PATH にも追加される）
   Start-Process -Wait -FilePath (Get-ChildItem -LiteralPath "$HOME\offline-dist\tools" -Filter "python-3.14.*-amd64.exe" | Select-Object -First 1).FullName -ArgumentList "/quiet", "InstallAllUsers=0", "PrependPath=1", "Include_test=0"
   # 2. Node.js をユーザのプログラムフォルダへ展開
   New-Item -ItemType Directory -Path "$env:LOCALAPPDATA\Programs\nodejs" -Force | Out-Null
   tar -xf (Get-ChildItem -LiteralPath "$HOME\offline-dist\tools" -Filter "node-v*-win-x64.zip" | Select-Object -First 1).FullName -C "$env:LOCALAPPDATA\Programs\nodejs" --strip-components=1
   # 3. npm のグローバルインストール先をユーザフォルダに設定
   & "$env:LOCALAPPDATA\Programs\nodejs\npm.cmd" config set prefix "$env:APPDATA\npm"
   # 4. ユーザ環境変数 PATH に Node.js と npm のグローバルインストール先を追加
   [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$env:LOCALAPPDATA\Programs\nodejs;$env:APPDATA\npm", "User")
   ```

2. PATHを反映するため、**PowerShellを開き直す**
3. 開き直したPowerShellで、Python/Node.jsを確認する

   ```powershell
   # Python と Node.js のバージョンを確認
   python --version
   node --version
   ```

   `Python 3.14.x`、`v24.x.x`が表示されれば完了。

## 5. npmパッケージをインストール

1. npmキャッシュから、npmパッケージをまとめてオフラインインストールし、確認する

   ```powershell
   # npmキャッシュから、一覧の npm パッケージをまとめてオフラインインストール
   npm install --global --offline --cache "$HOME\offline-dist\npm\npm-cache" (Get-Content "$HOME\offline-dist\npm\npm-packages.txt")
   # インストールした npm パッケージを確認
   npm ls --global --depth=0
   ```

   `npm error`が表示されず、一覧に`npm-packages.txt`のパッケージがすべて表示されれば完了。

## 6. pipパッケージをインストール

1. wheelから、pipパッケージをまとめてオフラインインストールし、確認する

   ```powershell
   # wheelから、一覧の pip パッケージをまとめてオフラインインストール
   python -m pip install --no-index --find-links "$HOME\offline-dist\pip\wheels" -r "$HOME\offline-dist\pip\pip-packages.txt"
   # インストールした pip パッケージを確認
   python -m pip show (Get-Content "$HOME\offline-dist\pip\pip-packages.txt")
   ```

   各パッケージの`Name:`と`Version:`が表示されれば完了。`WARNING: Package(s) not found`が表示された場合は、次の手順へ進まない。

## 7. VSCode 拡張機能をインストールする

Remote - SSH、WSL、Dev Containersは、接続先へVS Code Serverを配置する際にインターネットへ接続する。
閉域環境で使う場合は、接続先へVS Code Serverを別途配置する。

1. 0-4で保存した順序でVSIXをインストールし、インストール結果を確認する

   ```powershell
   # 1. 0-4で保存した順序で VSIX をインストール
   foreach ($FileName in Get-Content "$HOME\offline-dist\vsix\extensions.txt") {
       code --install-extension "$HOME\offline-dist\vsix\$FileName" --force
   }
   # 2. インストール結果を確認
   code --list-extensions --show-versions
   ```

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
       "chat.tools.global.autoApprove": false,
       // 閉域環境では更新確認が失敗するため、自動更新を無効化.
       "update.mode": "none",
       "extensions.autoUpdate": false,
       "extensions.autoCheckUpdates": false
   }
   ```

4. `Ctrl+S`で保存する。保存後、赤い波線が表示された場合は、`,`や`{ }`の過不足を確認する

## 9. コーディングエージェントにローカルLLMを設定する

閉域内でOpenAI互換APIを提供するLLMサーバ（vLLMなど）に接続する。
接続先は閉域内のLLMサーバだけとし、閉域外のサービスは設定しない。
以下の節のうち、利用するコーディングエージェントの節だけを実施し、最後に[LLMサーバとの接続を確認する](#-llmサーバとの接続を確認する)で確認する。

以下のプレースホルダーは、`< >`を含めて実際の値に置き換えてから実行する。そのまま実行しない。
APIキー、モデルID、URLは、LLMサーバの管理者または管理ドキュメントで確認する。

| プレースホルダー | 意味 | 置換例 |
| --- | --- | --- |
| `<api-key>` | LLMサーバから発行されたAPIキー | `sk-xxxxxxxx` |
| `<model-id>` | LLMサーバで利用可能なモデルID | `Qwen/Qwen3-Coder-30B-A3B-Instruct` |
| `localhost` | 自分のPCを指すホスト名。閉域内の別のサーバのLLMを使う場合は、そのホスト名に置き換える | `llm.example.local` |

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
6. Pi Agent Companionを使う場合は、プロジェクトのルートでnpmキャッシュからPiパッケージ`pi-vscode-sr`を導入する
   - 7.でインストールしたVSCode拡張機能（`serhioromano.vscode-pi-sr`）とPiを連携させるためのパッケージである。プロジェクトごとに実施する
   - Piの作業用ファイルは`.pi`ディレクトリに作成されるため、`.gitignore`に追記してGitの管理対象から外す

   ```powershell
   # 1. プロジェクトのルートへ移動
   Set-Location -LiteralPath '<project-root>'
   # 2. npmキャッシュから Pi Agent Companion のPiパッケージをプロジェクトへ導入
   #    pi-vscode-sr の postinstall（mkdir -p ~/.pi）は Windows で失敗するため、スクリプトを実行しない
   $env:npm_config_offline = 'true'
   $env:npm_config_cache = "$HOME\offline-dist\npm\npm-cache"
   $env:npm_config_ignore_scripts = 'true'
   pi install npm:pi-vscode-sr -l
   Remove-Item Env:npm_config_offline, Env:npm_config_cache, Env:npm_config_ignore_scripts
   # 3. Piの作業用ファイルを .gitignore に追記
   Add-Content -LiteralPath .gitignore -Value '.pi/review-requests/', '.pi/review-results/', '.pi/tmp/', '.pi/.vscode-ready'
   # 4. プロジェクトに導入された Piパッケージを一覧表示
   pi list
   ```

   一覧に`npm:pi-vscode-sr`が表示されれば完了。

### 🔌 LLMサーバとの接続を確認する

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
skills CLI（5.でインストール済み）は、指定したSkillsを`.agents\skills`へ追加する。導入済みの他のSkillsは削除しないが、同じ名前のSkillは上書きする。
`graphify agents install --project`は、プロジェクトにGraphify用の設定を追加する。
`<project-root>`は、対象プロジェクトのルートディレクトリ（`.git`があるディレクトリ）に置き換える。

1. プロジェクトのルートで、資材のリポジトリからAgent SkillsとGraphifyを導入し、一覧で確認する

   ```powershell
   # 1. プロジェクトのルートへ移動し、作業ディレクトリを設定
   Set-Location -LiteralPath '<project-root>'
   $Work = Join-Path $env:USERPROFILE "Downloads\offline-setup\skills"

   # 2. 各リポジトリを展開し、ローカルパスからSkillを導入
   foreach ($Source in (Get-Content "$HOME\offline-dist\skills\skills.json" -Raw | ConvertFrom-Json)) {
       $Dest = Join-Path $Work ($Source.Repo -replace '/', '__')
       New-Item -ItemType Directory -Path $Dest -Force | Out-Null
       tar -xf "$HOME\offline-dist\skills\$($Source.Repo -replace '/', '__').zip" -C $Dest --strip-components=1
       skills add $Dest --agent universal --yes --skill @($Source.Skills)
   }

   # 3. 6.でインストールした Graphify をプロジェクトへ導入
   graphify agents install --project

   # 4. プロジェクトに導入された Skills を一覧表示
   skills list
   ```

   `skills.json`に記載したSkill名がすべて一覧にあれば完了（導入済みのSkillsも一覧に表示される）。
   skills CLIは、指定したSkill名の一部がリポジトリに存在しなくてもエラーにしないため、記載したSkill名がすべて一覧にあることを確認する。
   不足している場合は、`skills.json`のSkill名の誤りや、リポジトリ側の変更を確認する。

## 13. OpenSpecをプロジェクトに導入

1. npmキャッシュからOpenSpec 1.17.0をインストールし、プロジェクトへ導入する

   ```powershell
   # 1. npmキャッシュから OpenSpec 1.17.0 をオフラインインストール
   npm install --global --offline --cache "$HOME\offline-dist\npm\npm-cache" "@fission-ai/openspec@1.17.0"
   openspec --version

   # 2. OpenSpecをプロジェクトへ導入（--force は旧形式のOpenSpec管理ファイルを確認なしで整理し、OpenSpecが生成したファイルを再生成する）
   Set-Location -LiteralPath '<project-root>'
   openspec init --tools agents --force --profile custom --no-animation
   openspec config set telemetry.enabled false
   ```

   `openspec --version`で`1.17.0`が表示され、プロジェクトのルートに`openspec`ディレクトリが作成されていれば完了。

## 🩺 トラブルシューティング

| 症状 | 主な原因 | 対処 |
| --- | --- | --- |
| 「認識されません」と表示され、コマンドが実行できない | インストールに失敗している、またはPATHが反映されていない | インストール時のエラーを確認する。PATHの設定後は、PowerShellを開き直す |
| PATHを変更したのに反映されない | 設定前に起動したPowerShellやVSCodeを使っている | PowerShellを開き直す。VSCodeの統合ターミナルの場合は、VSCodeを再起動する |
| `npm`などで「スクリプトの実行が無効になっている」と表示される | PowerShellの実行ポリシーで`.ps1`の実行が制限されている | `npm.cmd`のように`.cmd`を付けて実行する。実行ポリシーを変える場合は、組織の規程を確認したうえで`Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process`（現在のPowerShellにだけ適用）を使う |
| 0.で、作業ディレクトリの作成やファイルの書き込みが拒否される | ダウンロードフォルダへの書き込みが制限されている | `$Dist`と`$Work`を、書き込みできるディレクトリ（`$env:USERPROFILE\Desktop`配下など）に変更してから0-1を実行する |
| `settings.json`や`config.toml`、`models.json`で構文エラーになる | `,`や括弧、引用符の過不足、同じキーの重複 | VSCodeで開き、赤い波線の箇所を修正する |
| LLMサーバに接続できない | URL、APIキー、モデルIDの誤り、またはサーバの停止 | [LLMサーバとの接続を確認する](#-llmサーバとの接続を確認する)の表を参照する |
| 5.や13.で、npmキャッシュにパッケージがないというエラー（`ENOTCACHED`）になる | 0-2で取得していないパッケージやバージョンを指定している、または資材が古い | 開域側PCで0-1から資材を作り直して搬入する |
| 6.で、wheelが見つからない、または互換性がないというエラーになる | 0-3と閉域側でPythonのバージョンやアーキテクチャが異なる | 閉域側のPythonが3.14（x64）であることを確認する。異なる場合は資材を作り直す |
| 7.で、VSIXの依存関係が不足しているというエラーになる | 依存先の拡張機能が資材にない、またはインストール順序が誤っている | `extensions.txt`の順序でインストールしたか確認する。依存先が資材にない場合は、0-4の一覧に追加して資材を作り直す |
| 0-1で`SHA256 mismatch`と表示される | ダウンロードの途中でファイルが破損した、または配布元のファイルと一致しない | 検証を省略せず、0-1から再実行する。再実行しても一致しない場合は、その資材を使わない |
| 閉域環境で外部への通信が発生する、または更新確認のエラーが表示される | テレメトリー無効化の環境変数やVSCodeの設定が反映されていない | 1.と8.の設定を確認し、PowerShellやVSCodeを起動し直す |

## 🔖 参考文献

- [Documentation for Visual Studio Code](https://code.visualstudio.com/docs)
- [Install Visual Studio Code extensions - Install from a VSIX](https://code.visualstudio.com/docs/configure/extensions/extension-marketplace#_install-from-a-vsix)
- [Remote Development FAQ - Visual Studio Code](https://code.visualstudio.com/docs/remote/faq)
- [Installing PowerShell on Windows - Microsoft Learn](https://learn.microsoft.com/ja-jp/powershell/scripting/install/installing-powershell-on-windows)
- [Linking to releases - GitHub Docs](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases)
- [Git for Windows](https://gitforwindows.org/)
- [Git for Windows - Silent or Unattended Installation](https://github.com/git-for-windows/git/wiki/Silent-or-Unattended-Installation)
- [Using Python on Windows - Python documentation](https://docs.python.org/3/using/windows.html)
- [Node.js - Download](https://nodejs.org/en/download)
- [npm folders - npm Docs](https://docs.npmjs.com/cli/configuring-npm/folders)
- [Installing pandoc](https://pandoc.org/installing.html)
- [npm install - npm Docs](https://docs.npmjs.com/cli/commands/npm-install)
- [uv tool install - uv](https://docs.astral.sh/uv/reference/cli/#uv-tool-install)
- [pip download - pip documentation](https://pip.pypa.io/en/stable/cli/pip_download/)
- [pip install - pip documentation](https://pip.pypa.io/en/stable/cli/pip_install/)
- [jqlang/jq: Command-line JSON processor](https://github.com/jqlang/jq)
- [Pandoc - index](https://pandoc.org/)
- [BurntSushi/ripgrep](https://github.com/burntsushi/ripgrep)
- [Fission-AI/OpenSpec: Spec-driven development (SDD) for AI coding assistants.](https://github.com/Fission-AI/OpenSpec)
- [Claude Code - Anthropic](https://docs.anthropic.com/en/docs/claude-code/overview)
- [openai/codex](https://github.com/openai/codex)
- [GitHub Copilot CLI - GitHub Docs](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/use-copilot-cli)
- [opencode](https://opencode.ai/docs/)
- [Pi](https://pi.dev/)
- [git-cz](https://github.com/streamich/git-cz)
- [Vite+](https://viteplus.dev/guide)
- [pnpm](https://pnpm.io/)
- [Ruff](https://docs.astral.sh/ruff/)
- [pre-commit](https://pre-commit.com/)
- [vercel-labs/skills](https://github.com/vercel-labs/skills)
- [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify)
- [about_Telemetry - PowerShell | Microsoft Learn](https://learn.microsoft.com/ja-jp/powershell/module/microsoft.powershell.core/about/about_telemetry)
- [Data usage - Claude Code](https://docs.claude.com/en/docs/claude-code/data-usage)
