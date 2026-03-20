"""Tests for MatClaw configuration loading."""

from __future__ import annotations

import os

import pytest

from src.matclaw.config.base_config import (
    GitLabSettings,
    MatClawSettings,
    MatlabSettings,
    LLMSettings,
    FileDoctorSettings,
    LongTermMemorySettings,
)


def test_settings_load():
    """MatClawSettings should load with all defaults without raising."""
    s = MatClawSettings()
    assert s.matlab is not None
    assert s.llm is not None
    assert s.memory is not None
    assert s.debug is not None


def test_gitlab_settings_defaults():
    """GitLabSettings should have safe defaults."""
    gl = GitLabSettings()
    assert gl.base_url == "https://gitlab.com"
    assert gl.auto_file_on_fix is True
    assert gl.token == ""
    assert gl.project_id == ""


def test_gitlab_settings_from_env(monkeypatch):
    """GitLabSettings.from_env() should read GITLAB_TOKEN etc. from environment."""
    monkeypatch.setenv("GITLAB_TOKEN", "test-token-abc")
    monkeypatch.setenv("GITLAB_PROJECT_ID", "Abi5678/matclaw")
    monkeypatch.setenv("GITLAB_MR_IID", "7")

    gl = GitLabSettings.from_env()
    assert gl.token == "test-token-abc"
    assert gl.project_id == "Abi5678/matclaw"
    assert gl.mr_iid == "7"


def test_matlab_settings_defaults():
    s = MatlabSettings()
    assert s.enabled is True
    assert s.startup_timeout_seconds == 60


def test_llm_settings_defaults():
    s = LLMSettings()
    assert s.provider == "nvidia"
    assert "nemotron" in s.model.lower()


def test_file_doctor_settings():
    s = FileDoctorSettings()
    assert ".m" in s.allowed_suffixes
    assert s.max_file_size_bytes == 2_097_152


def test_long_term_memory_settings():
    s = LongTermMemorySettings()
    assert s.enabled is True
    assert s.auto_consolidate_every_n == 20


def test_matclaw_settings_gitlab_field():
    """MatClawSettings should include a gitlab field."""
    s = MatClawSettings()
    assert hasattr(s, "gitlab")
    assert isinstance(s.gitlab, GitLabSettings)
