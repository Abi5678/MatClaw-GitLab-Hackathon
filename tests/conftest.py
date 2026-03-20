"""
Shared pytest fixtures for MatClaw tests.
All tests run without a live MATLAB engine — MatlabBridge is mocked.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest


@pytest.fixture
def mock_bridge():
    """A MatlabBridge whose is_healthy() returns True and run_matlab_code returns (True, '42')."""
    bridge = MagicMock()
    bridge.is_healthy.return_value = True
    bridge.run_matlab_code.return_value = (True, "42")
    bridge.addpath.return_value = None
    return bridge


@pytest.fixture
def unhealthy_bridge():
    """A MatlabBridge that reports unhealthy (simulates MATLAB not running)."""
    bridge = MagicMock()
    bridge.is_healthy.return_value = False
    bridge.run_matlab_code.return_value = (False, "MATLAB bridge not available.")
    return bridge
