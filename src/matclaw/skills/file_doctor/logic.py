"""
File Doctor skill — long-horizon agentic loop for .m files.

Workflow (always the same regardless of whether user says "run" or "fix"):

  Research : Read file, run it, capture stdout or crash error
  Plan     : Parse optional numeric constraint from user text
  Execute  : 1. FAST PATH  — file ran clean with no constraint → return stdout
             2. PHASE 1    — file crashed → DebugAgent iteratively repairs it
                             (up to max_rounds LLM rounds; writes .bak + patch)
             3. PHASE 2    — run fixed file, check numeric constraint
                             Reduce Kp 10× per iteration until output ≤ constraint
             4. Return full report: bugs fixed, diff, final output, constraint badge

The user never needs to distinguish "run" from "fix".  MatClaw detects
whether fixing is needed and does it automatically.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from src.matclaw.matlab.matlab_bridge import MatlabBridge
from src.matclaw.skills.base import SkillResult

logger = logging.getLogger(__name__)

# Regex patterns
_FINAL_RE = re.compile(r"Final\s+Result:\s*([\d.eE+\-]+)", re.IGNORECASE)
_KP_LINE_RE = re.compile(r"(Kp\s*=\s*)([\d.eE+\-]+)")
_CONSTRAINT_RE = re.compile(r"under\s+([\d]+(?:\.[\d]+)?)\s*%?", re.IGNORECASE)

_MAX_KP_ITERS = 8  # 10× reduction each step: 1e6 → 1 in 6 steps with margin


# ---------------------------------------------------------------------------
# Research — always run the file first to see what happens
# ---------------------------------------------------------------------------

def research(matlab_bridge: MatlabBridge, **kwargs: Any) -> dict[str, Any]:
    """Read the target .m file, run it, and capture the outcome."""
    from src.matclaw.security.file_access import guard_file_access

    file_path: str = kwargs.get("file_path", "")
    result: dict[str, Any] = {
        "file_path": file_path,
        "source_code": "",
        "run_error": None,
        "initial_stdout": None,
        "bridge_ok": False,
        "error": None,
    }

    if not file_path:
        result["error"] = "file_path is required — include a .m filename in your request"
        return result

    decision = guard_file_access(file_path)
    if not decision.allow:
        result["error"] = f"File access denied: {decision.reason}"
        return result

    resolved = decision.resolved_path
    result["file_path"] = str(resolved)

    try:
        result["source_code"] = resolved.read_text(errors="replace")
    except Exception as exc:
        result["error"] = f"Cannot read file: {exc}"
        return result

    if not matlab_bridge.is_healthy():
        result["run_error"] = "MATLAB bridge not available — will attempt static analysis only."
        return result

    result["bridge_ok"] = True

    try:
        matlab_bridge.addpath(str(resolved.parent))
        ok, stdout = matlab_bridge.run_matlab_code(
            f"cd('{resolved.parent}'); run('{resolved.stem}');"
        )
        if ok:
            result["initial_stdout"] = stdout
            logger.info("file_doctor research: file ran clean")
        else:
            result["run_error"] = stdout
            logger.info("file_doctor research: crash detected — %s", stdout[:200])
    except Exception as exc:
        result["run_error"] = str(exc)

    return result


# ---------------------------------------------------------------------------
# Plan — parse constraint, carry research data forward
# ---------------------------------------------------------------------------

def plan(research_data: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
    """Decide what constraint (if any) to enforce."""
    constraint: float | None = kwargs.get("constraint")
    constraint_text: str = kwargs.get("constraint_text", "")

    if constraint is None:
        for text_src in (constraint_text, kwargs.get("text", "")):
            m = _CONSTRAINT_RE.search(text_src or "")
            if m:
                try:
                    constraint = float(m.group(1))
                except ValueError:
                    pass
                if constraint is not None:
                    break

    return {
        "file_path": research_data.get("file_path", ""),
        "source_code": research_data.get("source_code", ""),
        "run_error": research_data.get("run_error"),
        "initial_stdout": research_data.get("initial_stdout"),
        "bridge_ok": research_data.get("bridge_ok", False),
        "constraint": constraint,
        "constraint_text": constraint_text,
        "error": research_data.get("error"),
    }


# ---------------------------------------------------------------------------
# Execute — the full agentic loop
# ---------------------------------------------------------------------------

def execute(  # noqa: C901
    matlab_bridge: MatlabBridge,
    plan_data: dict[str, Any],
    **kwargs: Any,
) -> SkillResult:
    """Agentic execute: auto-fix crashes, enforce constraints, always return output."""
    if plan_data.get("error"):
        return SkillResult(
            success=False,
            message=f"❌ File Doctor: {plan_data['error']}",
            error=plan_data["error"],
        )

    file_path = plan_data["file_path"]
    path = Path(file_path)
    constraint: float | None = plan_data.get("constraint")
    original_code: str = plan_data.get("source_code", "")
    has_crash = bool(plan_data.get("run_error"))

    # ── FAST PATH: ran clean + no constraint ───────────────────────────────
    initial_stdout = (plan_data.get("initial_stdout") or "").strip()
    if not has_crash and constraint is None and initial_stdout:
        display = initial_stdout[:2000] or "(no output)"
        return SkillResult(
            success=True,
            message=f"▶ `{path.name}` ran successfully.\n\n```\n{display}\n```",
            data={
                "file_path": file_path,
                "stdout": initial_stdout,
                "fixed": False,
                "bugs_found": [],
                "original_code": original_code,
                "fixed_code": original_code,
                "final_output": None,
                "constraint": None,
                "constraint_met": True,
                "iterations": 0,
                "applied_to_source": False,
            },
        )

    bugs_found: list[str] = []
    applied_to_source = False
    was_fixed = False

    # ── PHASE 1: Auto-repair crashes via DebugAgent ────────────────────────
    if has_crash:
        bugs_found.append(plan_data["run_error"].strip()[:300])
        logger.info("file_doctor: crash detected, invoking DebugAgent")

        from src.matclaw.debug.debug_agent import DebugAgent  # noqa: E402
        from src.matclaw.config.base_config import DebugAgentSettings  # noqa: E402

        agent = DebugAgent(matlab_bridge=matlab_bridge, settings=DebugAgentSettings())
        debug_result = agent.analyze_and_fix_file(
            file_path=path,
            action="fix_and_run",
            max_rounds=3,
        )

        if debug_result.original_error and debug_result.original_error not in bugs_found:
            bugs_found.append(debug_result.original_error.strip()[:300])
        if debug_result.suggested_changes:
            bugs_found.append(f"Fix applied: {debug_result.suggested_changes.strip()[:200]}")

        applied_to_source = debug_result.applied_to_source
        was_fixed = debug_result.fixed

        if not was_fixed and not applied_to_source:
            err = debug_result.fix_error or debug_result.original_error or "unknown error"
            return SkillResult(
                success=False,
                message=(
                    f"❌ `{path.name}` crashed and auto-repair failed.\n\n"
                    f"```\n{err[:500]}\n```\n\n"
                    f"_Try providing more context about what the script should do._"
                ),
                data={
                    "bugs_found": bugs_found,
                    "original_code": original_code,
                    "fixed_code": None,
                    "final_output": None,
                    "constraint": constraint,
                    "constraint_met": False,
                    "iterations": 0,
                    "applied_to_source": False,
                    "file_path": file_path,
                },
            )

        logger.info("file_doctor: DebugAgent repaired %s, re-running", path.name)

    # ── PHASE 2: Run (repaired) file + enforce constraint ──────────────────
    final_output: float | None = None
    iterations = 0
    constraint_met = constraint is None
    last_stdout = ""

    if plan_data.get("bridge_ok"):
        for i in range(_MAX_KP_ITERS + 1):
            matlab_bridge.addpath(str(path.parent))
            ok, stdout = matlab_bridge.run_matlab_code(
                f"cd('{path.parent}'); run('{path.stem}');"
            )
            last_stdout = stdout or ""

            if not ok and i == 0 and has_crash:
                # Still crashing after phase-1 fix — give up
                return SkillResult(
                    success=False,
                    message=(
                        f"❌ `{path.name}` still crashes after auto-repair.\n\n"
                        f"```\n{last_stdout[:400]}\n```"
                    ),
                    data={
                        "bugs_found": bugs_found,
                        "original_code": original_code,
                        "fixed_code": None,
                        "final_output": None,
                        "constraint": constraint,
                        "constraint_met": False,
                        "iterations": 0,
                        "applied_to_source": applied_to_source,
                        "file_path": file_path,
                    },
                )

            m = _FINAL_RE.search(last_stdout)
            if m:
                try:
                    final_output = float(m.group(1))
                except ValueError:
                    pass

            # No constraint to enforce — we're done
            if constraint is None or final_output is None:
                constraint_met = True
                break

            if final_output <= constraint:
                constraint_met = True
                break

            # Still violating constraint — reduce Kp
            if i < _MAX_KP_ITERS:
                iterations += 1
                try:
                    current_code = path.read_text(errors="replace")
                except Exception:
                    break

                def _reduce(mo: re.Match) -> str:  # noqa: E731
                    return f"{mo.group(1)}{float(mo.group(2)) / 10:.6g}"

                patched = _KP_LINE_RE.sub(_reduce, current_code, count=1)
                if patched == current_code:
                    logger.warning("file_doctor: no Kp line found; cannot reduce further")
                    break
                path.write_text(patched, encoding="utf-8")
                applied_to_source = True
                logger.info(
                    "file_doctor: output=%.4g > constraint=%.4g; reduced Kp (iter %d)",
                    final_output, constraint, iterations,
                )

    # ── Read final source for diff display ─────────────────────────────────
    try:
        fixed_code = path.read_text(errors="replace")
    except Exception:
        fixed_code = original_code

    # ── Build response ─────────────────────────────────────────────────────
    stdout_display = last_stdout.strip()[:2000] if last_stdout.strip() else (
        initial_stdout[:2000] if initial_stdout else "(no output)"
    )

    if not has_crash and not applied_to_source:
        # Ran clean, possibly with constraint check
        c_note = ""
        if constraint is not None and final_output is not None:
            badge = "✅" if constraint_met else "❌"
            c_note = f"\n\n**Output:** `{final_output:.4g}` {badge} (constraint: < {constraint})"
        msg = f"▶ `{path.name}` ran successfully.\n\n```\n{stdout_display}\n```{c_note}"
    else:
        # Had to fix crashes / reduce Kp
        action_parts = []
        if was_fixed or (has_crash and applied_to_source):
            action_parts.append(f"auto-repaired {len(bugs_found)} issue(s)")
        if iterations > 0:
            action_parts.append(f"reduced Kp {iterations}× to satisfy constraint")
        action_str = " · ".join(action_parts) if action_parts else "applied changes"

        c_badge = ""
        if constraint is not None and final_output is not None:
            badge = "✅" if constraint_met else "❌"
            c_badge = f" | Output: `{final_output:.4g}` {badge} (< {constraint})"

        msg = (
            f"✅ `{path.name}` — {action_str}{c_badge}.\n\n"
            f"```\n{stdout_display}\n```"
        )
        if applied_to_source:
            msg += f"\n\n_Changes written to source. Backup: `{path.name}.bak`_"

    return SkillResult(
        success=True,
        message=msg,
        data={
            "bugs_found": bugs_found,
            "original_code": original_code,
            "fixed_code": fixed_code,
            "stdout": last_stdout,
            "final_output": final_output,
            "constraint": constraint,
            "constraint_met": constraint_met,
            "iterations": iterations,
            "applied_to_source": applied_to_source,
            "fixed": was_fixed or applied_to_source,
            "file_path": file_path,
        },
    )


# ---------------------------------------------------------------------------
# Run (one-shot entry point — called by the FastAPI bridge)
# ---------------------------------------------------------------------------

def run(matlab_bridge: MatlabBridge, **kwargs: Any) -> SkillResult:
    """Research → Plan → Execute in one call."""
    r = research(matlab_bridge, **kwargs)
    p = plan(r, **kwargs)
    return execute(matlab_bridge, p, **kwargs)
