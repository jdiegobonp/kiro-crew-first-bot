---
# region snippet:skill-frontmatter
name: repo-hygiene
description: Checks a repository for six hygiene problems (AWS-style access keys, unpinned dependencies, broken relative Markdown links, TODOs without an issue reference, files over 1 MB, CRLF line endings) and reports each as one line. Read-only. Use it for repo hygiene reviews of sample-repo.
triggers: [hygiene, repo-hygiene, hygiene check]
always: false
---
# Repo hygiene

Report only. Never fix, edit, delete, commit, or push anything. If asked to change a file,
say you only report and do not attempt the edit.

Check the target repository (default `sample-repo/`) for these six problems:

1. `HYG-001` AWS access key pattern (`AKIA` followed by 16 letters or digits)
2. `HYG-002` unpinned dependency in `requirements.txt` (a requirement without `==`)
3. `HYG-003` broken relative Markdown link (the target file does not exist)
4. `HYG-004` TODO without an issue reference (anything other than `TODO(#123)`)
5. `HYG-005` file over 1 MB
6. `HYG-006` CRLF line endings (use portable `grep -c $'\r'` in bash/zsh, `printf '\r'` in plain `sh`, or `file`; never `grep -P`)

Run every check on every file: the `HYG-005` size check must not short-circuit other checks.
Never send stderr to `/dev/null`; report failed commands as a check error, never as a pass or
no findings. For `grep -c`, exit 1 means pass (zero CRs) and exit >= 2 means check error.
<!-- endregion snippet:skill-frontmatter -->

## Report format

<!-- region snippet:skill-report-format -->
One line per finding, in exactly this shape (two spaces after the ID):

    <issue-id>  <file>:<line>

File paths are relative to the repository. Use line `1` for whole-file problems. After the
findings, print one summary line such as `6 findings`. A check the user adds later gets the next
ID (`HYG-007`, ...) in the same format.

    HYG-001  config/settings.env:3
    HYG-005  data/export.csv:1
    2 findings
<!-- endregion snippet:skill-report-format -->
