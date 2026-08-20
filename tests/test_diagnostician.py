import pytest
from unittest.mock import patch, MagicMock
from core.healing.diagnostician import AIDiagnostician, DiagnosticReport
from core.healing.detector import Incident

def test_diagnostician_rule_based_fallback():
    diagnostician = AIDiagnostician()
    incident = Incident(
        id="inc-123",
        service="order-service",
        severity="P1-Critical",
        incident_type="OOMKilled",
        title="OOMKilled detected",
        description="description",
        metrics_snapshot={}
    )
    
    with patch("core.config.settings.llm_api_key", ""), patch("os.environ.get", return_value=None):
        report = diagnostician.diagnose(incident)
        
    assert report.root_cause_category == "MEMORY_LEAK"
    assert report.recommended_action == "PATCH_RESOURCES"

def test_diagnostician_llm_integration():
    diagnostician = AIDiagnostician()
    incident = Incident(
        id="inc-456",
        service="payment-service",
        severity="P2-High",
        incident_type="LatencySpike",
        title="Latency Spike detected",
        description="description",
        metrics_snapshot={"p95_ms": 1200}
    )
    
    mock_report = DiagnosticReport(
        incident_id="inc-456",
        service="payment-service",
        confidence_score=0.95,
        root_cause_category="CAPACITY_EXHAUSTION",
        root_cause_summary="Simulated LLM summary",
        evidence_chain=["LLM evidence 1"],
        affected_components=["payment-service"],
        blast_radius="ISOLATED",
        suggested_fix="Scale it up",
        recommended_action="SCALE_OUT"
    )

    with patch("core.config.settings.llm_api_key", "fake-key"), \
         patch("google.genai.Client") as mock_client_cls:
        
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.parsed = mock_report
        mock_client.models.generate_content.return_value = mock_response
        mock_client_cls.return_value = mock_client
        
        report = diagnostician.diagnose(incident)
        
    assert report.root_cause_category == "CAPACITY_EXHAUSTION"
    assert report.root_cause_summary == "Simulated LLM summary"
    assert report.recommended_action == "SCALE_OUT"
    mock_client.models.generate_content.assert_called_once()
