# 🛠️ Windows開発環境とOpenSpec

Windows 11の開発環境を構築し、OpenSpecのMySDD（`mysdd`）Schemaで仕様駆動開発を行うためのRepository。

## 🚀 セットアップ

- [SETUP_ONLINE.md](docs/manual/SETUP_ONLINE.md)（Lite版。GitHub Copilotのみ）
- [SETUP_ONLINE_FULL.md](docs/manual/SETUP_ONLINE_FULL.md)（Full版。全コーディングエージェント）
- [SETUP_OFFLINE.md](docs/manual/SETUP_OFFLINE.md)（閉域環境向けLite版。GitHub Copilotのみ）
- [SETUP_OFFLINE_FULL.md](docs/manual/SETUP_OFFLINE_FULL.md)（閉域環境向けFull版。全コーディングエージェント）
- [INIT_PROJECT_ONLINE.md](docs/manual/INIT_PROJECT_ONLINE.md)（プロジェクトへの導入）
- [INIT_PROJECT_OFFLINE.md](docs/manual/INIT_PROJECT_OFFLINE.md)（閉域環境でのプロジェクトへの導入）
- [SETUP.one](docs/onenote/SETUP.one)（OneNote版。各手順書を1ページずつ収録）

OneNote版は、Agent Skill [markdown2onenote](.agents/skills/markdown2onenote/SKILL.md)でMarkdownから生成する。人手で使う場合の手順は[markdown2onenoteのREADME](.agents/skills/markdown2onenote/README.md)を参照する。手順書を更新した場合は、OneNoteがインストールされたWindowsで再生成してコミットする。

```powershell
# 手順書をOneNoteのページに変換し、docs/onenote/SETUP.one を書き出す。
python .agents/skills/markdown2onenote/main.py `
  docs/manual/SETUP_ONLINE.md docs/manual/SETUP_ONLINE_FULL.md `
  docs/manual/SETUP_OFFLINE.md docs/manual/SETUP_OFFLINE_FULL.md `
  docs/manual/INIT_PROJECT_ONLINE.md docs/manual/INIT_PROJECT_OFFLINE.md `
  --notebook 'Windows開発環境セットアップ 2026年度版' `
  --output docs/onenote/SETUP.one
```

セットアップ後、PowerShellでmiseを有効化する。

```powershell
# このPowerShellセッションでmise管理のToolを有効化する。
(&mise activate pwsh) | Out-String | Invoke-Expression

# OpenSpecのカスタムSchemaを検証する。
openspec schema validate mysdd --verbose
```

Schema検証が成功すれば利用準備は完了。失敗した場合は、Repositoryのルートで実行していることを確認する。

## 🔄 開発ワークフロー

Coding Agentへ次のSkillを順に指定する。

```text
# ISO観点を含む4つの計画Artifactを作成する。
$openspec-propose <変更内容>

# 要件定義書を別途生成する。
$generate-prd <change-name>

# 基本設計書を別途生成する。
$generate-hld <change-name>

# Tasksに従って実装する。
$openspec-apply-change <change-name>

# 実装とArtifactの整合性を検証する。
$openspec-verify-change <change-name>

# 検証済みChangeをArchiveする。
$openspec-archive-change <change-name>
```

MySDDはOpenSpec標準の4 ArtifactにISO/IEC/IEEE 12207とISO/IEC 25010の観点を追加する。
PRDとHLDはSchema Artifactではなく、Propose後に専用Agent Skillで生成する。

| Step | 完了結果 | 中断条件 |
| --- | --- | --- |
| Propose | ISO観点を含む4つの計画Artifactがある | ArtifactまたはISO観点が不足している |
| 文書生成 | 両生成SkillがMarkdownとDOCXを生成している | 必須入力または正本Markdownが不足している |
| Apply | Tasksと必要なテストが完了している | ApplyがBlocked、またはテストが失敗する |
| Verify | CRITICALな不整合がない | CRITICALな不整合がある |
| Archive | ChangeがArchiveされ、Delta Specが反映される | Verify未完了、またはArchiveが失敗する |

## 📄 ワークフロー全体で生成される成果物

```text
openspec/changes/<change-name>/
├─ proposal.md
├─ specs/<capability>/spec.md
├─ design.md
└─ tasks.md

openspec/publics/
├─ prd.md
├─ prd.docx
├─ hld.md
└─ hld.docx
```

Markdownが正本。DOCXはPandocで再生成され、Git管理外となる。

## ♻️ 文書の再生成

Proposal、Delta Spec、Designを更新した場合は、Coding Agentへ対象Changeを指定する。

```text
# 要件定義書を再生成する。
$generate-prd <change-name>

# 基本設計書を再生成する。
$generate-hld <change-name>
```

`generate-prd`はProposalとDelta Specを使用する。`generate-hld`はそれらに加え、
存在する場合はDesignも使用する。入力にない情報は補完せず、必要な箇所を
`TBD`とする。

## ✅ 継続的インテグレーション

Pull Requestおよび`main`へのPushでは、GitHub Actionsの`quality` Jobを
`ubuntu-latest`で実行する。OpenSpec、Markdown、Local Link、Python品質および
DOCX変換を検証する。

Windows向けセットアップはCI実行対象ではない。`docs/manual/`の手順書を
Review済み手順書として管理する。

## 📚 ドキュメント

- [OpenSpec標準ワークフロー](docs/references/OpenSpec-Workflow.md)
- [MySDDワークフロー](docs/references/MySDD-Workflow.md)
- [MySDDカスタムSchema仕様](docs/references/MySDD-Spec.md)
