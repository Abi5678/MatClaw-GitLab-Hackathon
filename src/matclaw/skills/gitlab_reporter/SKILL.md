# GitLab Reporter

## Purpose
File GitLab Issues and post Merge Request comments directly from MatClaw.
Used automatically by the debug agent when it fixes a MATLAB bug, and manually via natural language.

## When to Use
- After the debug agent fixes a `.m` file — auto-file an Issue with the bug details
- User asks to "file issue", "create ticket", "report bug", "open a gitlab issue"
- After code_reviewer runs — post findings as an MR comment
- When a skill fails and you want to track the failure in GitLab

## Inputs
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `title` | str | required | Issue title |
| `body` | str | `""` | Issue description (Markdown) |
| `labels` | list[str] | `["matclaw-auto"]` | GitLab issue labels |
| `action` | str | `"file_issue"` | `"file_issue"` or `"post_mr_comment"` |

## Outputs
```json
{
  "url": "https://gitlab.com/Abi5678/matclaw/-/issues/3",
  "iid": 3,
  "action": "file_issue"
}
```

## Constraints
- Requires `GITLAB_TOKEN` and `GITLAB_PROJECT_ID` environment variables
- MR comments additionally require `GITLAB_MR_IID`
- No-ops gracefully (returns `{"skipped": true}`) when credentials are missing

## RPI Loop
1. **Research**: Check GitLab credentials are present; validate token with a quick API call
2. **Plan**: Format the issue title/body; decide labels based on content
3. **Execute**: POST to GitLab Issues API or MR Notes API
