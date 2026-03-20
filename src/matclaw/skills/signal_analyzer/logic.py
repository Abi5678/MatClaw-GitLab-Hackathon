"""
Signal Analyzer skill — FFT-based spectral analysis via MATLAB.

RPI loop:
  Research : scan workspace for numeric arrays, check toolbox availability
  Plan     : choose target variable, sampling frequency, output path
  Execute  : run signal_fft.m template, parse result, return SkillResult
"""

from __future__ import annotations

import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from src.matclaw.matlab.matlab_bridge import MatlabBridge
from src.matclaw.skills.base import SkillResult

logger = logging.getLogger(__name__)

# Path to the MATLAB template shipped with this skill
_TEMPLATE_DIR = Path(__file__).parent / "templates"
_TEMPLATE_NAME = "signal_fft"


# ---------------------------------------------------------------------------
# Research
# ---------------------------------------------------------------------------

def research(matlab_bridge: MatlabBridge, **kwargs) -> dict[str, Any]:
    """
    Scan the MATLAB workspace for numeric arrays suitable for FFT.

    Returns:
        candidates  : list of (name, size) tuples for arrays >= 64 elements
        has_spt     : bool — Signal Processing Toolbox available
        workspace_ok: bool — could reach MATLAB
    """
    result: dict[str, Any] = {
        "candidates": [],
        "has_spt": False,
        "workspace_ok": False,
    }

    if not matlab_bridge.is_healthy():
        return result

    # List numeric variables with their sizes
    ok, out = matlab_bridge.run_matlab_code(
        "try; W=whos; "
        "names={}; sizes=[]; "
        "for k=1:numel(W); "
        "  if isnumeric(evalin('base',W(k).name)); "
        "    names{end+1}=W(k).name; "
        "    sizes(end+1)=W(k).bytes/8; "  # rough element count
        "  end; "
        "end; "
        "disp(strjoin(names,'|')); disp(num2str(sizes)); "
        "catch; disp(''); disp(''); end"
    )
    if ok and out.strip():
        lines = [l.strip() for l in out.strip().splitlines() if l.strip()]
        if lines:
            names = [n for n in lines[0].split("|") if n]
            try:
                sizes_raw = lines[1].split() if len(lines) > 1 else []
                sizes = [float(s) for s in sizes_raw]
            except ValueError:
                sizes = [0.0] * len(names)
            result["candidates"] = [
                (n, int(s)) for n, s in zip(names, sizes) if int(s) >= 64
            ]
            result["workspace_ok"] = True

    # Check for Signal Processing Toolbox
    ok2, out2 = matlab_bridge.run_matlab_code(
        "try; v=ver('signal'); disp(v.Name); catch; disp('none'); end"
    )
    result["has_spt"] = ok2 and "Signal" in out2

    return result


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

def plan(research_data: dict[str, Any], **kwargs) -> dict[str, Any]:
    """Choose the target signal variable and output settings."""
    signal_name: str = kwargs.get("signal_name", "")
    fs: float = float(kwargs.get("fs", 1000.0))
    n_harmonics: int = int(kwargs.get("n_harmonics", 3))

    candidates = research_data.get("candidates", [])

    # Auto-select: if no explicit name, pick the largest eligible array
    if not signal_name and candidates:
        signal_name = max(candidates, key=lambda t: t[1])[0]
    elif not signal_name:
        signal_name = "x"  # fallback default

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # Use caller-supplied plot_path if given, otherwise build an absolute path
    if kwargs.get("plot_path"):
        plot_path = str(Path(kwargs["plot_path"]).resolve())
    else:
        plot_dir = Path(__file__).resolve().parents[4] / "data" / "plots"
        plot_dir.mkdir(parents=True, exist_ok=True)
        plot_path = str(plot_dir / f"spectrum_{signal_name}_{timestamp}.png")

    return {
        "signal_name": signal_name,
        "fs": fs,
        "n_harmonics": n_harmonics,
        "plot_path": plot_path,
        "save_plot": True,
        "has_spt": research_data.get("has_spt", False),
    }


# ---------------------------------------------------------------------------
# Execute
# ---------------------------------------------------------------------------

def execute(matlab_bridge: MatlabBridge, plan_data: dict[str, Any], **kwargs) -> SkillResult:
    """Run the signal_fft MATLAB template and return a structured SkillResult."""
    signal_name = plan_data["signal_name"]
    fs = plan_data["fs"]
    n_harmonics = plan_data["n_harmonics"]
    plot_path = plan_data["plot_path"]
    save_plot = 1 if plan_data.get("save_plot", True) else 0

    if not matlab_bridge.is_healthy():
        return SkillResult(
            success=False,
            message="MATLAB bridge not available.",
            error="bridge_unhealthy",
        )

    # Add template directory to MATLAB path
    matlab_bridge.addpath(str(_TEMPLATE_DIR))

    # Call the template
    code = (
        f"r = {_TEMPLATE_NAME}("
        f"'{signal_name}', {fs}, {n_harmonics}, {save_plot}, '{plot_path}');"
        " disp(['DOMINANT:' num2str(r.dominant_freq)]);"
        " disp(['SNR:' num2str(r.snr_db)]);"
        " disp(['N:' num2str(r.sample_count)]);"
        " disp(['PLOT:' num2str(r.plot_saved)]);"
        " disp(['ERR:' r.error_msg]);"
        " harm_str = num2str(r.harmonics);"
        " disp(['HARM:' harm_str]);"
    )
    ok, out = matlab_bridge.run_matlab_code(code)

    if not ok:
        return SkillResult(
            success=False,
            message=f"signal_fft template failed: {out}",
            error=out,
        )

    # Parse output
    parsed: dict[str, Any] = {"signal_name": signal_name, "fs": fs, "plot_path": plot_path}
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("DOMINANT:"):
            try:
                parsed["dominant_freq_hz"] = float(line.split(":", 1)[1])
            except ValueError:
                pass
        elif line.startswith("SNR:"):
            try:
                parsed["snr_db"] = float(line.split(":", 1)[1])
            except ValueError:
                pass
        elif line.startswith("N:"):
            try:
                parsed["sample_count"] = int(float(line.split(":", 1)[1]))
            except ValueError:
                pass
        elif line.startswith("PLOT:"):
            parsed["plot_saved"] = line.split(":", 1)[1].strip() == "1"
        elif line.startswith("ERR:"):
            err = line.split(":", 1)[1].strip()
            if err:
                parsed["error_msg"] = err
        elif line.startswith("HARM:"):
            raw = line.split(":", 1)[1].strip()
            try:
                parsed["harmonics_hz"] = [float(v) for v in raw.split() if v]
            except ValueError:
                parsed["harmonics_hz"] = []

    if "error_msg" in parsed:
        return SkillResult(
            success=False,
            message=parsed["error_msg"],
            error=parsed["error_msg"],
            data=parsed,
        )

    # Build human interpretation
    dom = parsed.get("dominant_freq_hz", 0.0)
    snr = parsed.get("snr_db", 0.0)
    interp_parts = []
    if dom:
        # Common frequency hints
        if 49 <= dom <= 51:
            interp_parts.append(f"Dominant frequency {dom:.1f} Hz — possible 50 Hz power-line interference")
        elif 59 <= dom <= 61:
            interp_parts.append(f"Dominant frequency {dom:.1f} Hz — possible 60 Hz power-line interference")
        else:
            interp_parts.append(f"Dominant frequency {dom:.2f} Hz")
    if snr:
        quality = "clean" if snr > 30 else "moderate noise" if snr > 15 else "noisy"
        interp_parts.append(f"SNR {snr:.1f} dB ({quality} signal)")
    harmonics = parsed.get("harmonics_hz", [])
    if harmonics:
        interp_parts.append(f"Harmonics detected at {', '.join(f'{h:.1f}' for h in harmonics)} Hz")

    parsed["interpretation"] = ". ".join(interp_parts) + "." if interp_parts else "Analysis complete."

    return SkillResult(
        success=True,
        message=parsed["interpretation"],
        data=parsed,
    )


# ---------------------------------------------------------------------------
# Run (one-shot)
# ---------------------------------------------------------------------------

def run(matlab_bridge: MatlabBridge, **kwargs) -> SkillResult:
    """Research → Plan → Execute in one call."""
    r = research(matlab_bridge, **kwargs)
    p = plan(r, **kwargs)
    return execute(matlab_bridge, p, **kwargs)
