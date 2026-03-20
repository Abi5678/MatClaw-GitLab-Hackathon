# Code Reviewer

## Purpose
Perform static analysis and LLM-powered code review on any `.m` file.
Produces a quality score (0–100), a list of issues by line, and actionable suggestions.
Optionally posts findings as a GitLab Merge Request comment when `GITLAB_TOKEN` and `GITLAB_MR_IID` are set.

## When to Use
- User asks to "review code", "check my code", "lint", "analyze file quality", "review matclaw_demo.m"
- Before committing a `.m` file to a project
- After the debug agent fixes a file, to verify overall code health
- During CI/CD — run as part of a GitLab pipeline job

## Inputs
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `file_path` | str | required | Path to the `.m` file to review |
| `post_to_gitlab` | bool | `True` | Post findings as an MR comment if GitLab creds are available |

## Outputs
```json
{
  "score": 78,
  "grade": "B",
  "line_count": 45,
  "has_try_catch": true,
  "magic_numbers": 2,
  "todo_count": 1,
  "issues": [
    {"line": 12, "severity": "warning", "message": "Magic number 9.81 — consider named constant"},
    {"line": 27, "severity": "error", "message": "Undeclared variable 'EvolvedData'"}
  ],
  "suggestions": ["Add input validation with nargin checks", "Replace magic numbers with named constants"],
  "gitlab_issue_url": "https://gitlab.com/..."
}
```

## Constraints
- File must be readable by the MatClaw file access guard (`.m` only, under workspace roots)
- LLM-powered issue detection requires `NVIDIA_API_KEY` or `ANTHROPIC_API_KEY`
- GitLab MR comment requires `GITLAB_TOKEN`, `GITLAB_PROJECT_ID`, and `GITLAB_MR_IID`

## RPI Loop
1. **Research**: Read the file; run `static_check.m` template for quick MATLAB-side metrics
2. **Plan**: Decide whether to invoke LLM review and whether to post to GitLab
3. **Execute**: Combine static metrics + LLM issues into a score; optionally post MR comment
