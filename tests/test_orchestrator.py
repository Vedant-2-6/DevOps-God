import pytest
from unittest.mock import MagicMock, patch
from core.orchestrator.event_bus import OrchestratorBus
from core.healing.diagnostician import DiagnosticReport

def test_orchestrator_bus(mocker):
    # Mock diagnostician
    mock_diag = MagicMock()
    mock_report = DiagnosticReport(
        incident_id="INC-123456",
        service="auth-api",
        confidence_score=0.9,
        root_cause_category="Resource Exhaustion",
        root_cause_summary="Memory leak",
        evidence_chain=["OOMKilled"],
        affected_components=["pod-1"],
        suggested_fix="Increase memory limit",
        recommended_action="Restart pod with higher limit",
        blast_radius="Single pod"
    )
    mock_diag.diagnose.return_value = mock_report
    
    # Mock pipeline
    mock_pipeline = MagicMock()
    mock_state = MagicMock()
    mock_state.approved = True
    mock_state.policy_passed = True
    mock_pipeline.run.return_value = mock_state
    
    bus = OrchestratorBus()
    bus.diagnostician = mock_diag
    bus.pipeline = mock_pipeline
    
    alert = {
        "alertname": "HighMemoryUsage",
        "service": "auth-api",
        "description": "Auth api is using 95% memory",
        "metrics": {"mem_usage": 95}
    }
    
    result = bus.process_alert(alert)
    
    assert "Auto-Remediated" in result
    mock_pipeline.run.assert_called_once()
