<!-- markdownlint-disable MD013 -->

# Review format

`review.json` holds the alignment and the assessment. `main.py report`
validates it and writes the report.

## Example

```json
{
  "groups": [
    {
      "source": ["S0003"],
      "translation": ["T0003"],
      "verdict": "issue",
      "findings": [
        {
          "category": "number",
          "severity": "error",
          "message": "原文の once a day が「毎週1回」になっており、頻度が変わっている。",
          "suggestion": "このサービスは、毎日1回すべてのデータベースをコピーする。"
        }
      ]
    },
    {
      "source": ["S0004"],
      "translation": ["T0004"],
      "verdict": "correct",
      "findings": []
    }
  ],
  "source_only": [
    {
      "id": "S0007",
      "reason": "アップグレード中にバックアップを開始しないという禁止事項が訳文にない。",
      "suggestion": "データベースのアップグレード中は、バックアップを開始しない。"
    }
  ],
  "translation_only": [
    {
      "id": "T0020",
      "reason": "原文にない手順が追加されている。"
    }
  ]
}
```

## Fields

| Field | Content |
| --- | --- |
| `groups[].source` | Source segment IDs of the group, in reading order. At least one |
| `groups[].translation` | Translation segment IDs of the group, in reading order. At least one |
| `groups[].verdict` | `correct` or `issue` |
| `groups[].findings` | Empty for `correct`. At least one for `issue` |
| `findings[].category` | A category from [Review rules](review-rules.md) |
| `findings[].severity` | `error`, `warning`, or `info` |
| `findings[].message` | The issue in Japanese, with the evidence from the source |
| `findings[].suggestion` | Optional. The complete corrected Japanese of the translation segments |
| `source_only[].id` | A source segment without a translation |
| `source_only[].reason` | The missing content in Japanese |
| `source_only[].suggestion` | Optional. The Japanese to add |
| `source_only[].severity` | Optional. Defaults to `error` |
| `translation_only[].id` | A translation segment without a source |
| `translation_only[].reason` | Why it has no source, in Japanese |

## Validation

`main.py report` exits with code 1 and prints `invalid ...` lines when:

- an ID does not exist, or a translator note is used,
- a source or translation segment is not in any group or list,
- a segment is used more than once,
- a category, severity, or verdict is not one of the allowed values,
- a verdict and its findings do not match, or a message or reason is empty.

The report lists the findings by severity, then the source segments without a
translation as `omission` findings, then the translation segments without a
source and the translator notes.
