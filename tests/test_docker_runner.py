"""
Tests for DockerRunner — fully mocked, no real Docker calls.
"""
import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path


def _make_runner():
    with patch("shutil.which", return_value="/usr/bin/docker"):
        from core.infrastructure.docker_runner import DockerRunner
        return DockerRunner()


def test_docker_runner_build_and_run_success():
    runner = _make_runner()
    fake_dir = MagicMock(spec=Path)
    fake_dir.__str__ = lambda self: "/fake/project"

    def fake_run(cmd, **kwargs):
        r = MagicMock()
        r.returncode = 0
        r.stdout = "abc123def456\n"
        r.stderr = ""
        return r

    with patch("subprocess.run", side_effect=fake_run), \
         patch.object(runner, "_wait_healthy", return_value="healthy"):
        info = runner.build_and_run(fake_dir, "test-image", host_port=9999)

    assert info.status == "healthy"
    assert info.image_name == "test-image"
    assert info.host_port == 9999
    assert info.container_id == "abc123def456"


def test_docker_runner_build_failure():
    runner = _make_runner()
    fake_dir = MagicMock(spec=Path)
    fake_dir.__str__ = lambda self: "/fake/project"

    call_count = {"n": 0}

    def fake_run(cmd, **kwargs):
        r = MagicMock()
        call_count["n"] += 1
        if "build" in cmd:
            r.returncode = 1
            r.stderr = "Dockerfile parse error"
            r.stdout = ""
        else:
            r.returncode = 0
            r.stdout = ""
        return r

    with patch("subprocess.run", side_effect=fake_run):
        info = runner.build_and_run(fake_dir, "bad-image", host_port=9998)

    assert info.status == "error"
    assert "Dockerfile" in info.error


def test_docker_runner_list_running():
    runner = _make_runner()

    def fake_run(cmd, **kwargs):
        r = MagicMock()
        r.returncode = 0
        r.stdout = "my-app\tUp 2 minutes\t0.0.0.0:8080->8080/tcp\n"
        r.stderr = ""
        return r

    with patch("subprocess.run", side_effect=fake_run):
        rows = runner.list_running()

    assert len(rows) == 1
    assert rows[0]["name"] == "my-app"


def test_docker_runner_stop():
    runner = _make_runner()

    def fake_run(cmd, **kwargs):
        r = MagicMock()
        r.returncode = 0
        r.stdout = ""
        return r

    with patch("subprocess.run", side_effect=fake_run):
        ok = runner.stop("my-app")

    assert ok is True


def test_docker_runner_no_docker():
    with patch("shutil.which", return_value=None):
        from core.infrastructure import docker_runner as dr
        import importlib
        importlib.reload(dr)
        with pytest.raises(EnvironmentError, match="Docker not found"):
            dr.DockerRunner()
