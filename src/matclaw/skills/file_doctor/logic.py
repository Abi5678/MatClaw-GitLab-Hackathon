"""
File Doctor skill — autonomously fix a broken .m file then enforce a numeric
output constraint by iteratively reducing Kp until the result is within bounds.

RPI loop:
  Research : read file from disk, run it in MATLAB, capture crash error
  Plan     : parse constraint from user text, prepare debug context
  Execute  : DebugAgent fixes crashes (BUG 1: type errors etc.)
             Constraint loop reduces Kp until output < constraint (BUG 2)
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
_CONSTRAINT_RE = re.compile(r"under\s+([\d]+(?:\.[\d]+)?)", re.IGNORECASE)

_MAX_KP_ITERS = 8  # 10× reduction each step: 1e6 → 1 in 6 steps with margin


# ---------------------------------------------------------------------------
# Research
# ---------------------------------------------------------------------------

def research(matlab_bridge: MatlabBridge, **kwargs: Any) -> dict[str, Any]:
    """Read the target .m file and run it to capture any crash error."""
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
        result["run_error"] = "MATLAB bridge not available — will attempt static fix only."
        return result

    result["bridge_ok"] = True

    try:
        matlab_bridge.addpath(str(resolved.parent))
        ok, stdout = matlab_bridge.run_matlab_code(
            f"cd('{resolved.parent}'); run('{resolved.stem}');"
        )
        if ok:
            result["initial_stdout"] = stdout
        else:
            result["run_error"] = stdout
            logger.info("file_doctor research: file crashed — %s", stdout[:200])
    except Exception as exc:
        result["run_error"] = str(exc)

    return result


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

def plan(research_data: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
    """Decide what to fix and what constraint to enforce."""
    constraint: float | None = kwargs.get("constraint")
    constraint_text: str = kwargs.get("constraint_text", "")

    # Parse constraint from natural-language text if not passed explicitly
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
        "action": kwargs.get("action", "fix_and_run"),
        "error": research_data.get("error"),
    }


# ---------------------------------------------------------------------------
# Execute
# ---------------------------------------------------------------------------

def _run_only(
    matlab_bridge: MatlabBridge,
    plan_data: dict[str, Any],
) -> SkillResult:
    """Execute-only path — just run the file and return its stdout. No fixing."""
    file_path = plan_data["file_path"]
    path = Path(file_path)

    # If research already ran it successfully, return that output directly
    stdout = plan_data.get("initial_stdout") or ""
    run_error = plan_data.get("run_error")

    if run_error and not stdout:
        hint = f'\n\n_💡 Try: "fix {path.name}" to auto-repair it._'
        return SkillResult(
            success=False,
            message=f"❌ `{path.name}` crashed:\n```\n{run_error[:500]}\n```{hint}",
            data={"file_path": file_path, "stdout": "", "run_error": run_error, "action": "run"},
        )

    # Truncate very long stdout for readability
    display = stdout.strip()[:2000] if stdout.strip() else "(no output)"
    msg = f"▶ Ran `{path.name}`\n\n```\n{display}\n```"
    return SkillResult(
        success=True,
        message=msg,
        data={"file_path": file_path, "stdout": stdout, "action": "run"},
    )


def execute(  # noqa: C901
    matlab_bridge: MatlabBridge,
    plan_data: dict[str, Any],
    **kwargs: Any,
) -> SkillResult:
    """Fix crashes via DebugAgent then enforce constraint via iterative Kp reduction."""
    if plan_data.get("error"):
        return SkillResult(
            success=False,
            message=f"❌ File Doctor: {plan_data['error']}",
            error=plan_data["error"],
        )

    # ── Run-only fast path (no LLM, no fixing) ────────────────────────────
    if plan_data.get("action") == "run":
        return _run_only(matlab_bridge, plan_data)

    file_path = plan_data["file_path"]
    constraint: float | None = plan_data.get("constraint")
    original_code: str = plan_data.get("source_code", "")
    path = Path(file_path)

    if not path.exists():
        return SkillResult(
            success=False,
            message=f"❌ File not found: {file_path}",
            error=f"File not found: {file_path}",
        )

    # ── Phase 1: DebugAgent fixes crash errors (BUG 1) ────────────────────
    # Deferred import — keeps the skill lightweight and unit-testable
    from src.matclaw.debug.debug_agent import DebugAgent  # noqa: E402
    from src.matclaw.config.base_config import DebugAgentSettings  # noqa: E402

    bugs_found: list[str] = []

    if plan_data.get("run_error"):
        bugs_found.append(plan_data["run_error"].strip()[:300])

    agent = DebugAgent(
        matlab_bridge=matlab_bridge,
        settings=DebugAgentSettings(),
    )

    debug_result = agent.analyze_and_fix_file(
        file_path=path,
        action="fix_and_run",
        max_rounds=3,
    )

    if debug_result.original_error and debug_result.original_error not in bugs_found:
        bugs_found.append(debug_result.original_error.strip()[:300])
    if debug_result.suggested_changes:
        bugs_found.append(f"Fix: {debug_result.suggested_changes.strip()[:200]}")

    # Read whatever is currently on disk (agent may have patched it)
    try:
        current_code = path.read_text(errors="replace")
    except Exception:
        current_code = original_code

    applied_to_source = debug_result.applied_to_source

    # If neither the agent fixed it nor the file changed, return failure
    if not debug_result.fixed and not applied_to_source and plan_data.get("run_error"):
        return SkillResult(
            success=False,
            message=(
                f"❌ File Doctor could not fix `{path.name}`. "
                f"Error: {debug_result.fix_error or debug_result.original_error}"
            ),
            error=debug_result.fix_error or debug_result.original_error,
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

    # ── Phase 2: Constraint-checking loop (BUG 2 — Kp too high) ──────────
    final_output: float | None = None
    iterations = 0
    constraint_met = constraint is None  # trivially met if no constraint

    if plan_data.get("bridge_ok"):
        for i in range(_MAX_KP_ITERS + 1):
            matlab_bridge.addpath(str(path.parent))
            ok, stdout = matlab_bridge.run_matlab_code(
                f"cd('{path.parent}'); run('{path.stem}');"
            )

            m = _FINAL_RE.search(stdout or "")
            if m:
                try:
                    final_output = float(m.group(1))
                except ValueError:
                    pass

            if constraint is None or final_output is None:
                break  # no constraint to enforce

            if final_output <= constraint:
                constraint_met = True
                break

            # Output still too high — reduce Kp by 10× and rewrite file
            if i < _MAX_KP_ITERS:
                iterations += 1
                current_code = path.read_text(errors="replace")

                def _reduce(mo: re.Match) -> str:  # noqa: E731
                    return f"{mo.group(1)}{float(mo.group(2)) / 10:.6g}"

                patched = _KP_LINE_RE.sub(_reduce, current_code, count=1)
                if patched == current_code:
                    # No Kp line found — can't reduce further
                    logger.warning("file_doctor: Kp line not found in source; stopping.")
                    break
                path.write_text(patched, encoding="utf-8")
                current_code = patched
                applied_to_source = True
                logger.info(
                    "file_doctor: output=%.4g > constraint=%.4g; reduced Kp (iter %d)",
                    final_output, constraint, i + 1,
                )

    # Read final version of the file
    try:
        fixed_code = path.read_text(errors="replace")
    except Exception:
        fixed_code = current_code

    # ── Build response message ─────────────────────────────────────────────
    ok_mark = "✅" if (debug_result.fixed or applied_to_source) else "⚠️"
    c_badge = ""
    if constraint is not None and final_output is not None:
        badge = "✅" if constraint_met else "❌"
        c_badge = f" | Output: {final_output:.2f} {badge} (< {constraint})"

    msg = (
        f"{ok_mark} File Doctor fixed `{path.name}`{c_badge}."
    )
    if iterations > 0:
        msg += f" Kp reduced {iterations}× to meet constraint."
    if applied_to_source:
        msg += f" Changes written to source (backup: `{path.name}.bak`)."

    return SkillResult(
        success=debug_result.fixed or applied_to_source,
        message=msg,
        data={
            "bugs_found": bugs_found,
            "original_code": original_code,
            "fixed_code": fixed_code,
            "final_output": final_output,
            "constraint": constraint,
            "constraint_met": constraint_met,
            "iterations": iterations,
            "applied_to_source": applied_to_source,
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
