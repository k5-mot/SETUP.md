<!-- markdownlint-disable MD013 -->

# 📦 閉域環境プロジェクト導入手順 2026年度版

## 📝 概要

インターネットに接続できない閉域環境で、プロジェクトにAgent SkillsとOpenSpecを導入する手順書である。
プロジェクトごとに、プロジェクトのルートで実施する。

| 手順 | 実施する場面 |
| --- | --- |
| 1.、2. | プロジェクトごとに実施する |
| 3. | Piを使う場合に実施する |

> [!WARNING]
> 本書の手順は、プロジェクトのファイルを追加・更新する。
> 既存のプロジェクトでは、事前に変更をコミットし、実行後に`git status`で変更内容を確認する。

## 📑 目次

- [📝 概要](#-概要)
- [✅ 前提条件](#-前提条件)
- [🧰 導入するもの](#-導入するもの)
- [1. Agent Skillsを導入する](#1-agent-skillsを導入する)
- [2. OpenSpecを導入する](#2-openspecを導入する)
- [3. Pi Agent Companionを導入する](#3-pi-agent-companionを導入する)
- [🩺 トラブルシューティング](#-トラブルシューティング)
- [🔖 参考文献](#-参考文献)

## ✅ 前提条件

- 対象プロジェクトがGitで管理されていること
- 以下のコマンドが使えること
  - `skills`（skills CLI）
  - `graphify`（Graphify。pipパッケージ`graphifyy`）
  - `openspec`（OpenSpec 1.17.0）
  - `pi`（3.を実施する場合のみ）
- 搬入した資材が`$HOME\offline-dist`に展開され、以下があること

  ```text
  offline-dist/
  ├─ npm/npm-cache/          # npmキャッシュ（3.を実施する場合は pi-vscode-sr を含む）
  └─ skills/
     ├─ skills.json          # 導入するリポジトリとSkill名の一覧
     └─ <owner>__<repo>.zip  # Agent Skillsのリポジトリ
  ```

> [!IMPORTANT]
> `<project-root>`は、対象プロジェクトのルートディレクトリ（`.git`があるディレクトリ）に置き換えてから実行する。

## 🧰 導入するもの

- **Agent Skills（手順 1）**
  - [Matt Pocock Skills](https://github.com/mattpocock/skills)
  - [Graphify](https://github.com/Graphify-Labs/graphify)
  - [React](https://github.com/vercel-labs/agent-skills)
  - [Python](https://github.com/trailofbits/skills)
  - [Java / Spring Boot](https://github.com/github/awesome-copilot)
  - [Ponytail関連のSkills](https://github.com/DietrichGebert/ponytail)
- **OpenSpec（手順 2）**
  - [OpenSpec](https://github.com/Fission-AI/OpenSpec)：仕様駆動開発の支援
- **Piパッケージ（手順 3）**
  - [Pi Agent Companion](https://pi.dev/packages/pi-vscode-sr)（`pi-vscode-sr`）：VSCode拡張機能とPiの連携

## 1. Agent Skillsを導入する

Agent Skillsは、コーディングエージェントに作業手順や知識を与える指示ファイルの集まりである。
資材のリポジトリを展開し、`skills.json`に記載したSkillsを`.agents\skills`へ追加する。

> [!NOTE]
> 導入済みの他のSkillsは削除されないが、同じ名前のSkillは上書きされる。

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

   # 3. Graphify をプロジェクトへ導入
   graphify agents install --project

   # 4. プロジェクトに導入された Skills を一覧表示
   skills list
   ```

   `skills.json`に記載したSkill名がすべて一覧にあれば完了。

   > [!WARNING]
   > skills CLIは、指定したSkill名がリポジトリに存在しなくてもエラーにしない。
   > 不足している場合は、`skills.json`のSkill名の誤りやリポジトリ側の変更を確認する。

## 2. OpenSpecを導入する

1. OpenSpecをプロジェクトへ導入する

   ```powershell
   # 1. プロジェクトのルートへ移動
   Set-Location -LiteralPath '<project-root>'
   # 2. OpenSpecをプロジェクトへ導入し、テレメトリーを無効化
   openspec init --tools agents --force --profile custom --no-animation
   openspec config set telemetry.enabled false
   ```

   プロジェクトのルートに`openspec`ディレクトリが作成されていれば完了。

   > [!CAUTION]
   > `--force`は、旧形式のOpenSpec管理ファイルを確認なしで整理する。
   > OpenSpecが生成したファイルは再生成されるが、それ以外のファイルは削除されない。

## 3. Pi Agent Companionを導入する

Piを使う場合だけ実施する。
VSCode拡張機能（`serhioromano.vscode-pi-sr`）とPiを連携させるPiパッケージを、npmキャッシュからプロジェクトへ導入する。

1. Piパッケージを導入し、Piの作業用ファイルをGitの管理対象から外す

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

## 🩺 トラブルシューティング

| 症状 | 主な原因 | 対処 |
| --- | --- | --- |
| 「認識されません」と表示され、コマンドが実行できない | ツールがインストールされていない、またはPATHが反映されていない | 前提条件のコマンドがインストールされていることを確認し、PowerShellを開き直す |
| `skills.json`やzipが見つからない | 資材が`$HOME\offline-dist`に展開されていない | 前提条件の構成で資材が展開されていることを確認する |
| 3.で、npmキャッシュにパッケージがないというエラー（`ENOTCACHED`）になる | 資材のnpmキャッシュに`pi-vscode-sr`が含まれていない | `pi-vscode-sr`を含む資材を作り直して搬入する |
| Skillsが想定より多くインストールされる | `skills add`に`--skill`を付けずに実行した | `--skill`を付けて実行したか確認する。不要なSkillsは`skills remove <Skill名>`で削除する |

## 🔖 参考文献

- [vercel-labs/skills](https://github.com/vercel-labs/skills)
- [mattpocock/skills: Skills for Real Engineers. Straight from my .agents directory.](https://github.com/mattpocock/skills)
- [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify)
- [Fission-AI/OpenSpec: Spec-driven development (SDD) for AI coding assistants.](https://github.com/Fission-AI/OpenSpec)
- [Pi](https://pi.dev/)
- [npm config - npm Docs](https://docs.npmjs.com/cli/using-npm/config)
