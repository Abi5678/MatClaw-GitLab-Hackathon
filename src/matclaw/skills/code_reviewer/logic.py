"""
Code Reviewer skill — static analysis + LLM review of .m files.

RPI loop:
  Research : read file + run static_check.m template for quick metrics
  Plan     : decide LLM review depth and GitLab posting
  Execute  : combine static + LLM issues into score; optionally post MR comment
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from src.matclaw.matlab.matlab_bridge import MatlabBridge
from src.matclaw.skills.base import SkillResult

logger = logging.getLogger(__name__)

_TEMPLATE_DIR = Path(__file__).parent / "templates"
_TEMPLATE_NAME = "static_check"

# ---------------------------------------------------------------------------
# LLM system prompt for issue detection
# ---------------------------------------------------------------------------
_REVIEW_SYSTEM = (
    "You are an expert MATLAB code reviewer. "
    "Analyse the provided MATLAB source code for bugs, style issues, "
    "missing error handling, magic numbers, undeclared variables, and "
    "dimension mismatches. "
    "Return ONLY valid JSON with this exact shape:\n"
    '{"issues": [{"line": <int>, "severity": "error|warning|info", "message": "<text>"}], '
    '"suggestions": ["<text>", ...]}\n'
    "No prose outside the JSON block."
)


# ---------------------------------------------------------------------------
# Research
# ---------------------------------------------------------------------------

def research(matlab_bridge: MatlabBridge, **kwargs) -> dict[str, Any]:
    """Read the file and run static_check.m."""
    file_path: str = kwargs.get("file_path", "")
    result: dict[str, Any] = {
        "file_path": file_path,
        "source_code": "",
        "static": {},
        "bridge_ok": False,
    }

    if not file_path:
        result["error"] = "file_path is required"
        return result

    from src.matclaw.security.file_access import guard_file_access
    decision = guard_file_access(file_path)
    if not decision.allow:
        result["error"] = f"File not found: {decision.reason}"
        return result

    path = decision.resolved_path
    result["file_path"] = str(path)

    try:
        result["source_code"] = path.read_text(errors="replace")
    except Exception as exc:
        result["error"] = str(exc)
        return result

    if not matlab_bridge.is_healthy():
        return result

    # Run static_check.m
    matlab_bridge.addpath(str(_TEMPLATE_DIR))
    code = (
        f"r = {_TEMPLATE_NAME}('{path}'); "
        "disp(['LINES:' num2str(r.line_count)]); "
        "disp(['TRY:' num2str(r.has_try_catch)]); "
        "disp(['MAGIC:' num2str(r.magic_numbers)]); "
        "disp(['TODO:' num2str(r.todo_count)]); "
        "disp(['FCOUNT:' num2str(r.function_count)]); "
        "disp(['CRATIO:' num2str(r.comment_ratio)]); "
        "disp(['MERR:' r.error_msg]);"
    )
    ok, out = matlab_bridge.run_matlab_code(code)
    if ok:
        result["bridge_ok"] = True
        static: dict[str, Any] = {}
        for line in out.splitlines():
            line = line.strip()
            for key, dest in [
                ("LINES:", "line_count"),
                ("TRY:", "has_try_catch"),
                ("MAGIC:", "magic_numbers"),
                ("TODO:", "todo_count"),
                ("FCOUNT:", "function_count"),
                ("CRATIO:", "comment_ratio"),
            ]:
                if line.startswith(key):
                    try:
                        static[dest] = float(line[len(key):])
                    except ValueError:
                        pass
            if line.startswith("MERR:"):
                err = line[5:].strip()
                if err:
                    result["static_error"] = err
        result["static"] = static

    return result


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

def plan(research_data: dict[str, Any], **kwargs) -> dict[str, Any]:
    post_to_gitlab: bool = kwargs.get("post_to_gitlab", True)

    # Decide if LLM review is feasible
    try:
        from src.matclaw.llm.llm_client import resolve_api_key
        from src.matclaw.config.base_config import MatClawSettings
        s = MatClawSettings()
        key = resolve_api_key(s.llm.provider)
        use_llm = bool(key)
        provider = s.llm.provider
        model = s.llm.model
    except Exception:
        use_llm = False
        provider = "nvidia"
        model = ""

    # GitLab creds
    try:
        from src.matclaw.config.base_config import GitLabSettings
        gl = GitLabSettings.from_env()
        can_post = post_to_gitlab and bool(gl.token) and bool(gl.project_id) and bool(gl.mr_iid)
    except Exception:
        can_post = False
        gl = None

    return {
        "file_path": research_data.get("file_path", ""),
        "source_code": research_data.get("source_code", ""),
        "static": research_data.get("static", {}),
        "use_llm": use_llm,
        "provider": provider,
        "model": model,
        "can_post_gitlab": can_post,
        "gitlab_settings": gl,
        "error": research_data.get("error"),
    }


# ---------------------------------------------------------------------------
# Execute
# ---------------------------------------------------------------------------

def execute(matlab_bridge: MatlabBridge, plan_data: dict[str, Any], **kwargs) -> SkillResult:
    if plan_data.get("error"):
        return SkillResult(
            success=False,
            message=plan_data["error"],
            error=plan_data["error"],
        )

    source_code: str = plan_data["source_code"]
    static: dict = plan_data.get("static", {})
    file_path: str = plan_data["file_path"]
    issues: list[dict] = []
    suggestions: list[str] = []

    # --- LLM review --------------------------------------------------------
    if plan_data.get("use_llm") and source_code:
        try:
            from src.matclaw.llm.llm_client import call_chat_completion, resolve_api_key
            provider = plan_data["provider"]
            model = plan_data["model"]
            key = resolve_api_key(provider)
            user_msg = f"Review this MATLAB file ({Path(file_path).name}):\n\n```matlab\n{source_code[:4000]}\n```"
            text = call_chat_completion(
                provider=provider,
                model=model,
                system=_REVIEW_SYSTEM,
                messages=[{"role": "user", "content": user_msg}],
                api_key=key,
                max_tokens=1500,
            )
            # Parse JSON
            clean = text.strip()
            if "```" in clean:
                m = re.search(r"```(?:json)?\s*([\s\S]+?)```", clean)
                if m:
                    clean = m.group(1)
            i = clean.find("{")
            j = clean.rfind("}")
            if i >= 0 and j > i:
                payload = json.loads(clean[i:j+1])
                issues = payload.get("issues", [])
                suggestions = payload.get("suggestions", [])
        except Exception as exc:
            logger.warning("LLM review failed: %s", exc)

    # --- compute score -----------------------------------------------------
    line_count = int(static.get("line_count", 1)) or 1
    n_errors = sum(1 for iss in issues if iss.get("severity") == "error")
    n_warnings = sum(1 for iss in issues if iss.get("severity") == "warning")
    magic = int(static.get("magic_numbers", 0))
    has_try = bool(static.get("has_try_catch", False))
    comment_ratio = float(static.get("comment_ratio", 0.0))

    score = 100
    score -= n_errors * 15
    score -= n_warnings * 5
    score -= magic * 3
    score += 5 if has_try else 0
    score += int(comment_ratio * 10)  # up to +10 for well-commented code
    score = max(0, min(100, score))

    grade_map = [(90, "A"), (80, "B"), (70, "C"), (60, "D")]
    grade = next((g for threshold, g in grade_map if score >= threshold), "F")

    data = {
        "score": score,
        "grade": grade,
        "line_count": line_count,
        "function_count": int(static.get("function_count", 0)),
        "has_try_catch": has_try,
        "magic_numbers": magic,
        "todo_count": int(static.get("todo_count", 0)),
        "comment_ratio": round(comment_ratio, 2),
        "issues": issues,
        "suggestions": suggestions,
        "file_path": file_path,
    }

    msg = (
        f"Code review complete for `{Path(file_path).name}`. "
        f"Score: **{score}/100** (Grade {grade}). "
        f"Found {n_errors} error(s), {n_warnings} warning(s)."
    )

    # --- post to GitLab MR -------------------------------------------------
    if plan_data.get("can_post_gitlab") and plan_data.get("gitlab_settings"):
        try:
            from src.matclaw.skills.gitlab_reporter.logic import post_mr_comment
            comment_body = _build_mr_comment(data)
            url = post_mr_comment(comment_body, plan_data["gitlab_settings"])
            data["gitlab_comment_url"] = url
            msg += f" Posted to GitLab MR: {url}"
        except Exception as exc:
            logger.warning("Failed to post GitLab MR comment: %s", exc)

    return SkillResult(success=True, message=msg, data=data)


def _build_mr_comment(data: dict) -> str:
    """Build a markdown MR comment table from review data."""
    lines = [
        f"## 🔍 MatClaw Code Review — `{Path(data['file_path']).name}`",
        "",
        f"**Score:** {data['score']}/100 (Grade **{data['grade']}**) &nbsp;|&nbsp; "
        f"Lines: {data['line_count']} &nbsp;|&nbsp; "
        f"Functions: {data['function_count']} &nbsp;|&nbsp; "
        f"Comment ratio: {data['comment_ratio']*100:.0f}%",
        "",
    ]
    issues = data.get("issues", [])
    if issues:
        lines += [
            "### Issues",
            "",
            "| Line | Severity | Message |",
            "|------|----------|---------|",
        ]
        for iss in issues[:20]:
            sev = iss.get("severity", "info")
            emoji = "🔴" if sev == "error" else "🟡" if sev == "warning" else "🔵"
            lines.append(f"| {iss.get('line', '?')} | {emoji} {sev} | {iss.get('message', '')} |")
        lines.append("")
    suggestions = data.get("suggestions", [])
    if suggestions:
        lines += ["### Suggestions", ""]
        for s in suggestions[:5]:
            lines.append(f"- {s}")
        lines.append("")
    lines.append("*Generated by [MatClaw](https://gitlab.com/matclaw1/matclaw) autonomous code reviewer*")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Run (one-shot)
# ---------------------------------------------------------------------------

def run(matlab_bridge: MatlabBridge, **kwargs) -> SkillResult:
    r = research(matlab_bridge, **kwargs)
    p = plan(r, **kwargs)
    return execute(matlab_bridge, p, **kwargs)
