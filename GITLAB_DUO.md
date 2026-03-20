# MatClaw × GitLab Duo Integration

MatClaw is built to work **with** GitLab Duo, not just alongside it.
This document explains exactly how Duo AI features are used throughout the project.

---

## How MatClaw Uses GitLab Duo

### 1. Duo Chat — Ask About MATLAB Code

When MatClaw's debug agent fixes a `.m` file and files a GitLab Issue, engineers can
immediately open **Duo Chat** in the GitLab UI and ask:

```
"Explain the fix MatClaw applied to test.m"
"What does the nargin guard added to pid_eval.m do?"
"How can I prevent undefined variable errors in MATLAB?"
```

Duo Chat has full context of the issue body (original error + fix diff), making it
the perfect complement to MatClaw's autonomous fixes.

### 2. Duo Code Suggestions — Writing New Skills

When adding a new MatClaw skill (e.g. `src/matclaw/skills/my_skill/logic.py`),
GitLab Duo Code Suggestions auto-completes:

- The `research() → plan() → execute()` RPI pattern
- MATLAB bridge calls (`matlab_bridge.run_matlab_code(...)`)
- `SkillResult` return shapes

This makes extending MatClaw dramatically faster — new skills in minutes, not hours.

### 3. Duo Vulnerability Scanning — CI Security Gate

The `.gitlab-ci.yml` pipeline includes a SAST (Static Application Security Testing)
stage powered by GitLab Duo:

```yaml
sast:
  stage: test
  include:
    - template: Security/SAST.gitlab-ci.yml
```

This catches:
- Hardcoded API keys (NVIDIA, GitLab PATs)
- Unsafe `eval()` / `exec()` usage
- Dependency vulnerabilities in `pyproject.toml`

### 4. Duo Code Review — MR Analysis

When a contributor opens an MR to add a new skill, **Duo reviews the diff** and:
- Checks the skill follows the `research/plan/execute` contract
- Flags missing `try/except` blocks in MATLAB bridge calls
- Suggests docstrings for public functions

MatClaw's own `code_reviewer` skill also posts a comment to the same MR with
MATLAB-specific static analysis — **two layers of AI review on every MR**.

### 5. Duo Workflow — Issue → Fix → MR Loop

The full autonomous loop with Duo:

```
1. Engineer pushes .m file to GitLab
2. GitLab CI triggers MatClaw smoke test
3. MatClaw debug agent finds a bug → files GitLab Issue #N automatically
4. Engineer opens Issue #N → asks Duo Chat: "How do I fix this?"
5. Duo explains the fix; engineer creates MR
6. MatClaw code_reviewer posts MATLAB analysis as MR comment
7. Duo Code Suggestions helps complete the fix
8. MR merged → CI goes green → MatClaw learns from the fix via KnowledgeBase
```

---

## Setup for Duo Features

### Enable GitLab Duo in your group

1. Go to **https://gitlab.com/groups/matclaw1/-/settings/gitlab_duo**
2. Enable **Duo Pro** (trial active)
3. Assign seats to your account

### Environment Variables

```ini
# .env (local dev)
GITLAB_TOKEN=glpat-...          # PAT with api scope
GITLAB_PROJECT_ID=matclaw1/matclaw
```

```yaml
# GitLab CI/CD Variables (Settings → CI/CD → Variables)
GITLAB_TOKEN: glpat-...          # masked, protected
NVIDIA_API_KEY: nvapi-...        # masked
```

### Enable SAST in CI

Add to `.gitlab-ci.yml` (already included):
```yaml
include:
  - template: Security/SAST.gitlab-ci.yml
```

This auto-enables Duo-powered vulnerability scanning on every push.

---

## Why This Combination Wins

| Without MatClaw + Duo | With MatClaw + Duo |
|-----------------------|--------------------|
| Engineer manually debugs MATLAB error | MatClaw auto-fixes + files Issue |
| Engineer googles how to fix the error | Duo Chat explains the fix in context |
| Code review is manual | MatClaw posts MATLAB review + Duo reviews Python diff |
| Security is reactive | CI SAST catches issues before merge |
| Institutional knowledge is lost | MatClaw stores every fix in long-term memory |

**MatClaw handles the MATLAB domain knowledge. GitLab Duo handles the code intelligence.
Together they form a complete AI-assisted engineering workflow.**
