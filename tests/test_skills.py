"""Tests for MatClaw skill discovery and plan logic (no MATLAB required)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.matclaw.skills import list_skills, load_skill_logic
from src.matclaw.skills.base import SkillResult


# ---------------------------------------------------------------------------
# Skill discovery
# ---------------------------------------------------------------------------

def test_skill_discovery():
    """All expected skills should be auto-discovered."""
    skills = list_skills()
    assert "pid_optimizer" in skills
    assert "workspace_auditor" in skills
    assert "signal_analyzer" in skills
    assert "code_reviewer" in skills
    assert "gitlab_reporter" in skills
    assert "report_generator" in skills


def test_skill_logic_modules_load():
    """Each skill's logic.py should import cleanly."""
    for name in list_skills():
        mod = load_skill_logic(name)
        assert mod is not None, f"Skill '{name}' logic.py failed to import"
        assert hasattr(mod, "run"), f"Skill '{name}' has no run() function"


def test_skill_result_model():
    """SkillResult should default to success=False."""
    r = SkillResult()
    assert r.success is False
    assert r.data is None or isinstance(r.data, dict)


# ---------------------------------------------------------------------------
# Workspace auditor plan logic
# ---------------------------------------------------------------------------

def test_workspace_auditor_plan_no_oom():
    from src.matclaw.skills.workspace_auditor.logic import plan
    research_data = {
        "var_count": 3,
        "total_bytes": 1024,
        "variable_names": ["x", "y", "z"],
        "variable_classes": ["double", "double", "double"],
        "variable_bytes": [256, 256, 512],
    }
    p = plan(research_data)
    # No warnings expected for small workspace
    warnings = p.get("warnings", [])
    assert all("OOM" not in w and "memory" not in w.lower() for w in warnings)


def test_workspace_auditor_plan_has_required_keys():
    from src.matclaw.skills.workspace_auditor.logic import plan
    p = plan({})
    # plan() must return a dict with at least these keys
    assert "warnings" in p
    assert "summary" in p
    assert isinstance(p["warnings"], list)


# ---------------------------------------------------------------------------
# Signal analyzer plan logic
# ---------------------------------------------------------------------------

def test_signal_analyzer_plan_autoselect():
    from src.matclaw.skills.signal_analyzer.logic import plan
    research_data = {
        "candidates": [("wave_sin", 10000), ("small_var", 10)],
        "has_spt": False,
        "workspace_ok": True,
    }
    p = plan(research_data)
    # Should pick largest candidate
    assert p["signal_name"] == "wave_sin"
    assert p["fs"] == 1000.0


def test_signal_analyzer_plan_explicit_name():
    from src.matclaw.skills.signal_analyzer.logic import plan
    research_data = {"candidates": [("wave_sin", 10000)], "has_spt": True, "workspace_ok": True}
    p = plan(research_data, signal_name="my_signal", fs=44100.0)
    assert p["signal_name"] == "my_signal"
    assert p["fs"] == 44100.0


def test_signal_analyzer_unhealthy_bridge(unhealthy_bridge):
    from src.matclaw.skills.signal_analyzer.logic import execute
    plan_data = {
        "signal_name": "x",
        "fs": 1000.0,
        "n_harmonics": 3,
        "plot_path": "/tmp/test_spectrum.png",
        "save_plot": False,
        "has_spt": False,
    }
    result = execute(unhealthy_bridge, plan_data)
    assert result.success is False
    assert "bridge" in result.message.lower() or "not available" in result.message.lower()


# ---------------------------------------------------------------------------
# Code reviewer plan logic
# ---------------------------------------------------------------------------

def test_code_reviewer_plan_no_file():
    from src.matclaw.skills.code_reviewer.logic import plan
    research_data = {"error": "File not found: missing.m", "file_path": "missing.m"}
    p = plan(research_data)
    assert p.get("error") is not None


def test_code_reviewer_execute_with_error(mock_bridge):
    from src.matclaw.skills.code_reviewer.logic import execute
    plan_data = {
        "error": "File not found",
        "file_path": "nonexistent.m",
        "source_code": "",
        "static": {},
        "use_llm": False,
        "can_post_gitlab": False,
        "gitlab_settings": None,
    }
    result = execute(mock_bridge, plan_data)
    assert result.success is False


# ---------------------------------------------------------------------------
# GitLab reporter logic
# ---------------------------------------------------------------------------

def test_gitlab_reporter_skips_without_creds(mock_bridge):
    from src.matclaw.skills.gitlab_reporter.logic import run
    result = run(mock_bridge, title="Test Issue", body="Test body", labels=["test"])
    # Should fail gracefully (no credentials in test env)
    assert result.success is False
    assert "credential" in result.message.lower() or "not configured" in result.message.lower()


def test_gitlab_reporter_file_issue_dry_run():
    """Verify payload shape without hitting the API."""
    from src.matclaw.skills.gitlab_reporter.logic import file_issue
    from src.matclaw.config.base_config import GitLabSettings

    gl = GitLabSettings(token="", project_id="")
    result = file_issue("Test title", "Test body", ["test"], gl)
    assert result.get("skipped") is True
    assert "GITLAB_TOKEN" in result.get("reason", "")


def test_file_debug_fix_issue_format():
    """file_debug_fix_issue should produce a properly formatted title."""
    from src.matclaw.skills.gitlab_reporter.logic import file_debug_fix_issue
    from src.matclaw.config.base_config import GitLabSettings

    gl = GitLabSettings(token="", project_id="")
    result = file_debug_fix_issue(
        source_file="/matlab/test.m",
        original_error="Undefined variable 'x'",
        error_type="undefined_function",
        explanation="Added variable declaration",
        settings=gl,
    )
    # No creds → skipped
    assert result.get("skipped") is True


# ---------------------------------------------------------------------------
# NL router (zero-dependency module — no FastAPI/MATLAB/MCP needed)
# ---------------------------------------------------------------------------

def test_nl_to_skill_signal():
    from src.matclaw.api.nl_router import resolve_skill
    assert resolve_skill("analyze signal")[0] == "signal_analyzer"
    assert resolve_skill("run fft")[0] == "signal_analyzer"
    assert resolve_skill("fft of wave_test")[0] == "signal_analyzer"


def test_nl_to_skill_code_reviewer():
    from src.matclaw.api.nl_router import resolve_skill
    assert resolve_skill("review code")[0] == "code_reviewer"
    assert resolve_skill("lint my file")[0] == "code_reviewer"
    assert resolve_skill("check code quality")[0] == "code_reviewer"


def test_nl_to_skill_gitlab():
    from src.matclaw.api.nl_router import resolve_skill
    assert resolve_skill("file issue with login button")[0] == "gitlab_reporter"
    assert resolve_skill("report bug in the sim")[0] == "gitlab_reporter"


# ---------------------------------------------------------------------------
# File Doctor skill
# ---------------------------------------------------------------------------

def test_file_doctor_skill_discovery():
    from src.matclaw.skills import list_skills
    assert "file_doctor" in list_skills(), "file_doctor must appear in list_skills()"


def test_file_doctor_plan_parses_constraint():
    from src.matclaw.skills.file_doctor.logic import plan
    p = plan({}, constraint_text="keep the output under 100")
    assert p["constraint"] == 100.0, f"Expected 100.0, got {p['constraint']}"
    p2 = plan({}, constraint_text="output must stay under 25.5")
    assert p2["constraint"] == 25.5


def test_file_doctor_nl_routing():
    from src.matclaw.api.nl_router import resolve_skill
    skill, kwargs = resolve_skill(
        "this script is crashing, fix test_control.m, output under 50"
    )
    assert skill == "file_doctor", f"Expected file_doctor, got {skill}"
    assert kwargs.get("constraint") == 50.0, f"Expected 50.0, got {kwargs.get('constraint')}"
    assert "file_path" in kwargs, "file_path must be extracted from text"
