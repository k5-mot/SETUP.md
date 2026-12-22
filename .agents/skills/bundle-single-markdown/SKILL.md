---
name: bundle-single-markdown
description: Use when combining several directories and files into one Markdown file, for example to give a codebase or part of it to an AI as context. Each file becomes a section with its path as the heading and its content in a code block. Do not use for merging Markdown documents into one readable document.
---

# Bundle files into one Markdown

Collect the given directories and files and write them into one Markdown file.
The output starts with a directory tree. Each text file follows as a section
whose heading is its path and whose body is a fenced code block.

## Check inputs

Confirm the following before running the script.

- Every path exists. Paths are shown relative to the current directory, so run
  from the repository root.
- The user agrees with the output path. An existing file is replaced.
- The inputs contain no secrets such as `.env` files or credentials. Exclude
  them with `--exclude`, because the output is meant to be shared with an AI.

If a condition is not met, do not run the script. Report the missing condition.

## Bundle

<!-- markdownlint-disable MD013 -->

```powershell
# Bundle directories and files into one Markdown file in the given order
python .agents/skills/bundle-single-markdown/main.py '<directory>' '<file>' --output '<output.md>' --title '<title>' --exclude '<glob>'
```

<!-- markdownlint-enable MD013 -->

- Paths: directories and files, in output order. A directory is listed with
  directories before files at each level. Inside a Git repository, files
  ignored by `.gitignore` are left out. Outside Git, hidden files and
  `__pycache__` are left out. A file given twice appears once.
- `--output`: Markdown file to write. Required.
- `--title`: level-1 heading. Defaults to `Bundle`.
- `--exclude`: glob matched against the displayed path and the file name.
  Repeat it for more patterns.
- `--max-bytes`: files larger than this are listed as skipped. Defaults to
  1,000,000 bytes.

Binary files, files that are not UTF-8, and files over `--max-bytes` are
listed under `Skipped files` with the reason, without their content.

## Verify and report

Confirm that the command exits with code 0 and that the log line reports the
expected `files=` and `skipped=` counts. Return the absolute path of the output
file and the skipped files, if any. On failure, report the error message.
