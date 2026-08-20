"""Tests for TUI render functions — no live terminal needed."""
import pytest
from unittest.mock import MagicMock, patch


def _make_state():
    state = MagicMock()
    state.cluster_name = "devops-god-cluster"
    state.kubernetes_version = "1.29"
    state.node_count = 3
    state.slo_compliance = 99.9
    state.active_incidents = 0
    state.services = {}
    state.system_metrics.cpu_percent = 45.0
    state.system_metrics.memory_percent = 60.0
    state.system_metrics.memory_used_gb = 4.5
    state.system_metrics.disk_percent = 30.0
    state.system_metrics.network_sent_mb = 12.0
    state.system_metrics.network_recv_mb = 8.0
    return state


def test_render_header_no_incidents():
    from cli.tui import render_header
    state = _make_state()
    panel = render_header(state, tick=0)
    assert panel is not None


def test_render_services_empty():
    from cli.tui import render_services
    panel = render_services(_make_state())
    assert panel is not None


def test_render_telemetry():
    from cli.tui import render_telemetry
    panel = render_telemetry(_make_state())
    assert panel is not None


def test_render_footer():
    from cli.tui import render_footer
    panel = render_footer()
    assert panel is not None


def test_render_docker_no_docker():
    with patch("shutil.which", return_value=None):
        from cli import tui
        import importlib; importlib.reload(tui)
        panel = tui.render_docker()
    assert panel is not None


def test_bar_helper():
    from cli.tui import _bar
    # Green bar for low %
    b = _bar(20)
    assert "green" in b
    # Yellow bar for warn range
    b = _bar(75)
    assert "yellow" in b
    # Red bar for critical range
    b = _bar(95)
    assert "red" in b
