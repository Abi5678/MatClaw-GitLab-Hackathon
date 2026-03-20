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
NL_MAP = {
    # signal analyzer
    "analyze signal": "signal_analyzer",
    "run fft": "signal_analyzer",
    "fft": "signal_analyzer",
    "frequency": "signal_analyzer",
    "spectrum": "signal_analyzer",
    # pid optimizer
    "pid": "pid_optimizer",
    "tune": "pid_optimizer",
    "optimize": "pid_optimizer",
    "gains": "pid_optimizer",
    # workspace
    "audit": "workspace_auditor",
    "workspace": "workspace_auditor",
    "vars": "workspace_auditor",
    "variables": "workspace_auditor",
    # code reviewer
    "review": "code_reviewer",
    "check": "code_reviewer",
    "lint": "code_reviewer",
    "score": "code_reviewer",
    # gitlab reporter
    "issue": "gitlab_reporter",
    "bug": "gitlab_reporter",
    "report": "gitlab_reporter",
    # simulink
    "simulink": "simulink_runner",
    "simulate": "simulink_runner",
}


def _resolve_skill(text: str) -> tuple[str, dict]:
    """Return (skill_name, kwargs) from natural language text."""
    lower = text.lower()
    skill = None
    for kw, s in NL_MAP.items():
        if kw in lower:
            skill = s
            break

    if skill is None:
        # maybe user typed the skill name directly
        for s in list_skills():
            if s in lower:
                skill = s
                break

    if skill is None:
        skill = "workspace_auditor"  # safe default

    # extract common kwargs from text
    kwargs: dict[str, Any] = {}
    words = text.split()
    for i, w in enumerate(words):
        # file path
        if w.endswith(".m") or w.endswith(".slx"):
            kwargs["file_path"] = w
        # variable name for signal analyzer
        if skill == "signal_analyzer" and i > 0 and not w.startswith("-"):
            prev = words[i - 1].lower()
            if prev in ("signal", "analyze", "fft", "spectrum", "of"):
                kwargs["signal_name"] = w
        # fs
        if w.isdigit() and int(w) in (100, 250, 500, 1000, 2000, 4000, 8000, 44100):
            kwargs["fs"] = int(w)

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
        result = mod.run(bridge, **kwargs)

        # build plot URL if a file was generated
        plot_url = None
        plot_path = (result.data or {}).get("plot_path") or kwargs.get("plot_path")
        if plot_path and Path(plot_path).exists():
            plot_url = "/plots/" + Path(plot_path).name

        return RunResponse(
            success=result.success,
            skill=skill_name,
            message=result.message,
            data=result.data or {},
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
