"""
MatClaw NL Router — maps natural-language phrases to skill names.

This module has zero heavy dependencies (no FastAPI, no MATLAB, no MCP)
so it can be imported freely in tests, CI, and from any context.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# Ordered by specificity — longer / more-specific phrases MUST come first
# so that "generate report" matches before the bare word "report".
NL_MAP: list[tuple[str, str]] = [
    # file doctor — self-healing (MUST be before "review", "run", "simulate")
    ("fix this script",     "file_doctor"),
    ("fix the math",        "file_doctor"),
    ("fix and run",         "file_doctor"),
    ("self heal",           "file_doctor"),
    ("crashing",            "file_doctor"),
    ("unstable",            "file_doctor"),
    ("overshoot",           "file_doctor"),
    ("heal",                "file_doctor"),
    # report generator (must be before "report" → gitlab)
    ("generate report",     "report_generator"),
    ("create report",       "report_generator"),
    ("write report",        "report_generator"),
    # signal analyzer
    ("analyze signal",      "signal_analyzer"),
    ("run fft",             "signal_analyzer"),
    ("fft",                 "signal_analyzer"),
    ("frequency analysis",  "signal_analyzer"),
    ("spectrum",            "signal_analyzer"),
    # pid optimizer
    ("pid optimizer",       "pid_optimizer"),
    ("tune pid",            "pid_optimizer"),
    ("pid",                 "pid_optimizer"),
    ("tune gains",          "pid_optimizer"),
    ("optimize gains",      "pid_optimizer"),
    # workspace auditor
    ("audit workspace",     "workspace_auditor"),
    ("audit",               "workspace_auditor"),
    ("workspace",           "workspace_auditor"),
    ("list vars",           "workspace_auditor"),
    ("list variables",      "workspace_auditor"),
    # code reviewer
    ("review code",         "code_reviewer"),
    ("review",              "code_reviewer"),
    ("check code",          "code_reviewer"),
    ("lint",                "code_reviewer"),
    ("analyze file",        "code_reviewer"),
    # simulink
    ("run simulink",        "simulink_runner"),
    ("simulink",            "simulink_runner"),
    ("simulate",            "simulink_runner"),
    # gitlab reporter (generic "report" goes last)
    ("file issue",          "gitlab_reporter"),
    ("create issue",        "gitlab_reporter"),
    ("report bug",          "gitlab_reporter"),
    ("gitlab issue",        "gitlab_reporter"),
]


def resolve_skill(text: str, known_skills: list[str] | None = None) -> tuple[str, dict[str, Any]]:
    """Return ``(skill_name, kwargs)`` derived from a natural-language string.

    Args:
        text: The user's free-text input.
        known_skills: Optional list of registered skill names used as a
            fallback when no NL_MAP phrase matches.

    Returns:
        A ``(skill_name, kwargs)`` tuple.  ``kwargs`` is populated with
        any inline parameters parsed from *text* (file paths, gains, fs …).
    """
    lower = text.lower()
    skill: str | None = None

    # 1. Match longest / most-specific phrase first
    for kw, s in NL_MAP:
        if kw in lower:
            skill = s
            break

    # 2. Fallback: user typed the skill name directly (e.g. "signal_analyzer")
    if skill is None and known_skills:
        for s in known_skills:
            if s in lower or s.replace("_", " ") in lower:
                skill = s
                break

    # 3. Ultimate default
    if skill is None:
        skill = "workspace_auditor"

    # ── extract inline kwargs from text ───────────────────────────────────
    kwargs: dict[str, Any] = {}
    words = text.split()

    for i, w in enumerate(words):
        prev = words[i - 1].lower() if i > 0 else ""

        # .m / .slx file — resolve to absolute path (strip trailing punctuation first)
        wclean = w.rstrip(".,;:!?")
        if wclean.endswith(".slx") or wclean.endswith(".mdl"):
            kwargs["model_name"] = Path(wclean).stem
        elif wclean.endswith(".m"):
            p = Path(wclean)
            if not p.is_absolute():
                cwd = Path.cwd()
                # Search common project layouts: matlab/, scripts/, then root
                for subdir in ("matlab", "scripts", ""):
                    candidate = cwd / subdir / wclean if subdir else cwd / wclean
                    if candidate.is_file():
                        p = candidate
                        break
                else:
                    p = cwd / wclean  # doesn't exist yet — default to cwd root
            kwargs["file_path"] = str(p)

        # signal name for signal_analyzer
        if skill == "signal_analyzer" and prev in ("signal", "analyze", "fft", "spectrum", "of"):  # noqa: E501
            kwargs.setdefault("signal_name", w)

        # model name for simulink_runner
        if skill == "simulink_runner" and prev in ("model", "run") and w.lower() != "simulink":
            kwargs.setdefault("model_name", w)

        # sampling frequency
        if w.isdigit() and int(w) in (100, 200, 250, 500, 1000, 2000, 4000, 8000, 44100):
            kwargs.setdefault("fs", int(w))

        # PID gains: "Kp=2.0 Ki=0.5 Kd=0.1"
        for gain in ("Kp", "Ki", "Kd"):
            if w.lower().startswith(gain.lower() + "="):
                try:
                    kwargs[gain] = float(w.split("=", 1)[1])
                except ValueError:
                    pass

    # If we hit the default (workspace_auditor) but a .m file was mentioned,
    # route to file_doctor instead — "run X.m" should execute the file,
    # not audit the workspace.
    if skill == "workspace_auditor" and kwargs.get("file_path"):
        skill = "file_doctor"
        # Decide action based on intent word
        if re.search(r"\b(run|execute|launch)\b", lower):
            kwargs["action"] = "run"        # just execute, skip LLM fix
        elif re.search(r"\b(fix|repair|heal|debug)\b", lower):
            kwargs["action"] = "fix_and_run"
        else:
            kwargs["action"] = "run"        # safe default when file is present

    # file_doctor: parse numeric constraint ("under 100" or "under 20%") + pass full sentence
    if skill == "file_doctor":
        cm = re.search(r"under\s+([\d]+(?:\.[\d]+)?)\s*%?", text, re.IGNORECASE)
        if cm:
            try:
                kwargs["constraint"] = float(cm.group(1))
            except ValueError:
                pass
        kwargs["constraint_text"] = text

    return skill, kwargs
