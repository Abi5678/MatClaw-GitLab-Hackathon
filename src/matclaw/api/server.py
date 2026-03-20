"""
MatClaw FastAPI bridge — connects React V2 frontend to the Python/MATLAB backend.

Endpoints:
  POST /api/run     — run any skill via NL or direct name
  GET  /api/status  — MATLAB bridge health + session info
  GET  /api/skills  — list available skills
  GET  /plots/{filename} — serve generated plot PNGs
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# ── path setup ────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.matclaw.config.base_config import MatClawSettings
from src.matclaw.matlab.matlab_bridge import MatlabBridge
from src.matclaw.skills import list_skills, load_skill_logic

logger = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="MatClaw API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated plots
PLOTS_DIR = ROOT / "data" / "plots"
PLOTS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/plots", StaticFiles(directory=str(PLOTS_DIR)), name="plots")

# ── MATLAB bridge (singleton) ─────────────────────────────────────────────────
_settings = MatClawSettings()
_settings.matlab.enabled = True
_settings.matlab.session_name = os.environ.get("MATLAB_SESSION", "MatClawShared")
_bridge: MatlabBridge | None = None


def get_bridge() -> MatlabBridge:
    global _bridge
    if _bridge is None:
        _bridge = MatlabBridge(_settings.matlab)
        try:
            _bridge.start()
        except Exception as e:
            logger.warning("MATLAB bridge start failed: %s", e)
    return _bridge


# ── NL router ─────────────────────────────────────────────────────────────────
# Ordered by specificity — longer/more-specific phrases first
NL_MAP = [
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


def _resolve_skill(text: str) -> tuple[str, dict]:
    """Return (skill_name, kwargs) from natural language text."""
    lower = text.lower()
    skill = None

    # Match longest/most-specific phrase first
    for kw, s in NL_MAP:
        if kw in lower:
            skill = s
            break

    if skill is None:
        # user typed the skill name directly (e.g. "signal_analyzer")
        for s in list_skills():
            if s in lower or s.replace("_", " ") in lower:
                skill = s
                break

    if skill is None:
        skill = "workspace_auditor"  # safe default

    # ── extract kwargs from text ──────────────────────────────────────────
    kwargs: dict[str, Any] = {}
    words = text.split()

    for i, w in enumerate(words):
        prev = words[i - 1].lower() if i > 0 else ""

        # .m / .slx file — resolve to absolute path
        if w.endswith(".slx") or w.endswith(".mdl"):
            stem = Path(w).stem
            kwargs["model_name"] = stem  # simulink_runner takes name without extension
        elif w.endswith(".m"):
            p = Path(w)
            if not p.is_absolute():
                p = ROOT / p
            kwargs["file_path"] = str(p)

        # signal name for signal_analyzer
        if skill == "signal_analyzer" and prev in ("signal", "analyze", "fft", "spectrum", "of"):
            kwargs.setdefault("signal_name", w)

        # model name for simulink_runner (word after "model" or "run", not "simulink" itself)
        if skill == "simulink_runner" and prev in ("model", "run") and w.lower() != "simulink":
            kwargs.setdefault("model_name", w)

        # sampling frequency
        if w.isdigit() and int(w) in (100, 200, 250, 500, 1000, 2000, 4000, 8000, 44100):
            kwargs.setdefault("fs", int(w))

        # PID gains from "Kp=2.0 Ki=0.5 Kd=0.1"
        for gain in ("Kp", "Ki", "Kd"):
            if w.lower().startswith(gain.lower() + "="):
                try:
                    kwargs[gain] = float(w.split("=", 1)[1])
                except ValueError:
                    pass

    return skill, kwargs


# ── Models ────────────────────────────────────────────────────────────────────
class RunRequest(BaseModel):
    text: str
    skill: str | None = None
    kwargs: dict[str, Any] = {}


class RunResponse(BaseModel):
    success: bool
    skill: str
    message: str
    data: dict[str, Any] = {}
    plot_url: str | None = None
    error: str | None = None


# ── Endpoints ─────────────────────────────────────────────────────────────────
@app.get("/api/status")
def status():
    bridge = get_bridge()
    healthy = bridge.is_healthy()
    sessions: list[str] = []
    try:
        import matlab.engine
        sessions = list(matlab.engine.find_matlab())
    except Exception:
        pass
    return {
        "matlab_connected": healthy,
        "session": _settings.matlab.session_name,
        "shared_sessions": sessions,
        "skills": list_skills(),
        "version": "2.0.0",
    }


@app.get("/api/skills")
def skills():
    return {"skills": list_skills()}


@app.post("/api/run", response_model=RunResponse)
def run_skill(req: RunRequest):
    bridge = get_bridge()

    # resolve skill + kwargs
    if req.skill and req.skill in list_skills():
        skill_name = req.skill
        kwargs = req.kwargs
    else:
        skill_name, kwargs = _resolve_skill(req.text)
        kwargs.update(req.kwargs)

    # make plot paths absolute — always use absolute PLOTS_DIR
    import time as _time
    ts_stamp = _time.strftime("%Y%m%d_%H%M%S")
    kwargs["plot_path"] = str(PLOTS_DIR / f"{skill_name}_{ts_stamp}.png")

    logger.info("Running skill=%s kwargs=%s", skill_name, kwargs)

    try:
        mod = load_skill_logic(skill_name)

        # report_generator needs output_dir kwarg, not plot_path
        if skill_name == "report_generator":
            kwargs.pop("plot_path", None)
            kwargs["output_dir"] = str(ROOT / "data" / "reports")
            Path(kwargs["output_dir"]).mkdir(parents=True, exist_ok=True)

        result = mod.run(bridge, **kwargs)

        # build plot URL if a PNG was saved
        plot_url = None
        plot_path = (result.data or {}).get("plot_path") or kwargs.get("plot_path")
        if plot_path and Path(str(plot_path)).exists():
            plot_url = "/plots/" + Path(str(plot_path)).name

        # ── enrich message per skill ──────────────────────────────────────
        data = result.data or {}
        msg = result.message or ""

        if skill_name == "workspace_auditor" and data.get("variables"):
            top = sorted(data["variables"], key=lambda v: v.get("bytes", 0), reverse=True)[:5]
            lines = [f"- **{v['name']}** — {v['bytes']/1024:.1f} KB ({v['class']})" for v in top]
            msg += f"\n\n**Top variables:**\n" + "\n".join(lines)
            msg += f"\n\n_Total: {data.get('total_bytes', 0)/1024/1024:.2f} MB across {len(data['variables'])} vars_"

        elif skill_name == "pid_optimizer" and data.get("metrics"):
            m = data["metrics"]
            g = data.get("gains", {})
            iters = data.get("iterations", "?")
            msg += (
                f"\n\n**Final gains:** Kp=`{g.get('Kp', '?'):.4f}` "
                f"Ki=`{g.get('Ki', '?'):.4f}` Kd=`{g.get('Kd', '?'):.4f}`"
                f"\n⏱ **Rise time:** {m.get('rise_time', '?'):.3f}s"
                f"\n📈 **Overshoot:** {m.get('overshoot_pct', '?'):.2f}%"
                f"\n🔁 **Iterations:** {iters}"
            )

        elif skill_name == "code_reviewer" and data.get("score") is not None:
            issues = data.get("issues", [])
            errs = [i for i in issues if i.get("severity") == "error"]
            warns = [i for i in issues if i.get("severity") == "warning"]
            if errs:
                msg += "\n\n**Errors:**\n" + "\n".join(f"- L{i.get('line','?')}: {i.get('message','')}" for i in errs[:5])
            if warns:
                msg += "\n\n**Warnings:**\n" + "\n".join(f"- L{i.get('line','?')}: {i.get('message','')}" for i in warns[:5])
            suggs = data.get("suggestions", [])
            if suggs:
                msg += "\n\n**Suggestions:**\n" + "\n".join(f"- {s}" for s in suggs[:3])

        elif skill_name == "report_generator" and data.get("report_path"):
            msg += f"\n\n📄 Report saved to `{data['report_path']}`"

        elif skill_name == "simulink_runner":
            status = data.get("status", "unknown")
            stop_t = data.get("stop_time", "?")
            msg += f"\n\n**Status:** {status}  **Stop time:** {stop_t}s"
            if data.get("error_log"):
                msg += f"\n⚠️ {data['error_log'][:200]}"

        return RunResponse(
            success=result.success,
            skill=skill_name,
            message=msg,
            data=data,
            plot_url=plot_url,
            error=result.error,
        )
    except Exception as exc:
        logger.exception("Skill %s failed: %s", skill_name, exc)
        return RunResponse(
            success=False,
            skill=skill_name,
            message=str(exc),
            error=str(exc),
        )


@app.get("/api/run-matlab")
def run_matlab(code: str):
    """Quick MATLAB eval endpoint for testing."""
    bridge = get_bridge()
    ok, out = bridge.run_matlab_code(code)
    return {"ok": ok, "output": out}


@app.get("/api/status/full")
def status_full():
    """Extended status with MATLAB workspace summary."""
    bridge = get_bridge()
    healthy = bridge.is_healthy()
    sessions: list[str] = []
    workspace_vars = 0
    try:
        import matlab.engine
        sessions = list(matlab.engine.find_matlab())
    except Exception:
        pass
    if healthy:
        ok, out = bridge.run_matlab_code("w = whos; disp(numel(w));")
        if ok:
            try:
                workspace_vars = int(out.strip())
            except Exception:
                pass
    return {
        "matlab_connected": healthy,
        "session": _settings.matlab.session_name,
        "shared_sessions": sessions,
        "workspace_vars": workspace_vars,
        "skills": list_skills(),
        "plots_count": len(list(PLOTS_DIR.glob("*.png"))),
        "version": "2.0.0",
    }
