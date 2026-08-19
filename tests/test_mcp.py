import pytest
import os
from api.mcp_server import scan_security, estimate_cost, diagnose_and_remediate, scaffold_project

def test_mcp_scan_security(mocker):
    mocker.patch.dict(os.environ, {"DEVOPS_GOD_LIVE_MODE": "0"})
    result = scan_security()
    assert "Security Posture Score" in result

def test_mcp_estimate_cost(mocker):
    mocker.patch.dict(os.environ, {"DEVOPS_GOD_LIVE_MODE": "0"})
    result = estimate_cost()
    assert "Estimated Total Monthly Cost" in result

def test_mcp_diagnose_and_remediate(mocker):
    mocker.patch.dict(os.environ, {"DEVOPS_GOD_LIVE_MODE": "0"})
    mocker.patch('core.healing.remediator.get_collector')
    result = diagnose_and_remediate("test-service")
    assert "Remediation Plan Generated" in result

def test_mcp_scaffold_project(tmp_path):
    result = scaffold_project("mcp-test-service", str(tmp_path))
    assert "Successfully created" in result
    assert (tmp_path / "mcp-test-service").exists()
