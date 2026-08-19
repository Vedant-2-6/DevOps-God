import pytest
import os
from unittest.mock import MagicMock
from core.healing.remediator import RemediationEngine, K8S_AVAILABLE, GITHUB_AVAILABLE
from core.healing.detector import Incident
from core.healing.diagnostician import DiagnosticReport

@pytest.fixture
def mock_incident():
    return Incident(
        id="INC-123",
        service="order-service",
        severity="CRITICAL",
        incident_type="OOMKilled",
        status="OPEN",
        title="Test Incident",
        description="A test incident.",
        metrics_snapshot={}
    )

@pytest.fixture
def mock_diagnostician_patch():
    return DiagnosticReport(
        incident_id="INC-123",
        service="order-service",
        confidence_score=0.99,
        root_cause_category="MEMORY_LEAK",
        root_cause_summary="Memory leak detected.",
        evidence_chain=["OOMKilled event"],
        affected_components=["order-service-pod-1"],
        blast_radius="ISOLATED",
        suggested_fix="Patch resources",
        recommended_action="PATCH_RESOURCES"
    )

def test_remediator_offline_mode(mock_incident, mock_diagnostician_patch, mocker):
    mocker.patch.dict(os.environ, {"DEVOPS_GOD_LIVE_MODE": "0"})
    mocker.patch('core.healing.remediator.get_collector') # mock the collector to avoid state dependency
    
    engine = RemediationEngine()
    plan = engine.plan_and_execute(mock_incident, mock_diagnostician_patch)
    
    assert plan.strategy == "PATCH_RESOURCES"
    assert plan.service == "order-service"
    assert len(plan.actions) == 3
    # Check that live API wasn't actually called (since it's offline mode)
    assert "[LIVE]" not in plan.actions[0].output
    
def test_remediator_live_patch(mock_incident, mock_diagnostician_patch, mocker):
    mocker.patch.dict(os.environ, {"DEVOPS_GOD_LIVE_MODE": "1", "GITHUB_TOKEN": "mock_token"})
    mocker.patch('core.healing.remediator.get_collector')
    
    # Mock kubernetes
    mock_k8s_client = MagicMock()
    mocker.patch('kubernetes.config.load_kube_config')
    mocker.patch('kubernetes.client.AppsV1Api', return_value=mock_k8s_client)
    
    # Mock github
    mock_github = MagicMock()
    mock_repo = MagicMock()
    mock_pr = MagicMock()
    mock_pr.html_url = "https://github.com/mock/pull/1"
    mock_repo.create_pull.return_value = mock_pr
    mock_github.return_value.get_repo.return_value = mock_repo
    mocker.patch('core.healing.remediator.Github', mock_github)
    
    engine = RemediationEngine()
    # Force K8S_AVAILABLE just in case it failed to import earlier in the module
    engine.k8s_client = mock_k8s_client
    
    plan = engine.plan_and_execute(mock_incident, mock_diagnostician_patch)
    
    assert plan.strategy == "PATCH_RESOURCES"
    # Ensure kubernetes was called
    mock_k8s_client.patch_namespaced_deployment.assert_called_once_with(
        name="order-service", 
        namespace="production", 
        body={"spec": {"template": {"spec": {"containers": [{"name": "order-service", "resources": {"limits": {"memory": "1024Mi"}, "requests": {"memory": "512Mi"}}}]}}}}
    )
    assert "[LIVE]" in plan.actions[0].output
    
    # Ensure Github was called
    mock_repo.create_pull.assert_called_once()
    assert "[LIVE]" in plan.actions[1].output
