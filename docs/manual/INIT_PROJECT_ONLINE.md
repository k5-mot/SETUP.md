<!-- markdownlint-disable MD013 -->

# 📦 プロジェクト導入手順 2026年度版

## 📝 概要

プロジェクトに、Agent SkillsとOpenSpecを導入する手順書である。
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
  - [🧠 Matt Pocock Skills](#-matt-pocock-skills)
  - [📊 Graphify](#-graphify)
  - [💻 プログラミング系スキル](#-プログラミング系スキル)
  - [✅ 導入したSkillsを確認する](#-導入したskillsを確認する)
- [2. OpenSpecを導入する](#2-openspecを導入する)
- [3. Pi Agent Companionを導入する](#3-pi-agent-companionを導入する)
- [🩺 トラブルシューティング](#-トラブルシューティング)
- [🔖 参考文献](#-参考文献)

## ✅ 前提条件

- インターネットに接続できること
- 対象プロジェクトがGitで管理されていること
- 以下のコマンドが使えること
  - `npx`（Node.js 24）
  - `graphify`（Graphify。pipパッケージ`graphifyy`）
  - `openspec`（OpenSpec 1.17.0）
  - `pi`（3.を実施する場合のみ）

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
skills CLIは、指定したSkillsを`.agents\skills`へ追加する。

> [!NOTE]
> 導入済みの他のSkillsは削除されないが、同じ名前のSkillは上書きされる。

1. プロジェクトのルートへ移動する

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

1. Graphify用の設定をプロジェクトへ追加する

   ```powershell
   # Graphify をプロジェクトへ導入
   graphify agents install --project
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

   `--skill`に指定したSkill名がすべて一覧にあれば完了。

   > [!WARNING]
   > skills CLIは、指定したSkill名がリポジトリに存在しなくてもエラーにしない。
   > 不足している場合は、Skill名の誤りやリポジトリ側の変更を確認する。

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
VSCode拡張機能（`serhioromano.vscode-pi-sr`）とPiを連携させるPiパッケージを、プロジェクトへ導入する。

1. Piパッケージを導入し、Piの作業用ファイルをGitの管理対象から外す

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

## 🩺 トラブルシューティング

| 症状 | 主な原因 | 対処 |
| --- | --- | --- |
| 「認識されません」と表示され、コマンドが実行できない | ツールがインストールされていない、またはPATHが反映されていない | 前提条件のコマンドがインストールされていることを確認し、PowerShellを開き直す |
| `npx skills`が失敗する | ネットワークやプロキシの問題 | エラーメッセージの`npm error`の行を確認する |
| Skillsが想定より多くインストールされる | `--skill`を付けずに`--yes`で実行した | `--skill`を付けて実行したか確認する。不要なSkillsは`npx skills@latest remove <Skill名>`で削除する |

## 🔖 参考文献

- [vercel-labs/skills](https://github.com/vercel-labs/skills)
- [mattpocock/skills: Skills for Real Engineers. Straight from my .agents directory.](https://github.com/mattpocock/skills)
- [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify)
- [Fission-AI/OpenSpec: Spec-driven development (SDD) for AI coding assistants.](https://github.com/Fission-AI/OpenSpec)
- [Pi](https://pi.dev/)
