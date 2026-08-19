import pytest
import os
from unittest.mock import MagicMock
from core.pipeline.guided import GuidedPipeline
from core.security.scanner import SecurityAuditReport

def test_pipeline_policy_failure(mocker):
    # Mock scanner to fail
    mock_scanner = MagicMock()
    mock_report = MagicMock()
    mock_report.posture_score = 50
    mock_scanner.scan.return_value = mock_report
    
    pipeline = GuidedPipeline(scanner=mock_scanner)
    state = pipeline.run("order-service", "scale up")
    
    assert state.policy_passed is False
    assert state.approved is False
    
def test_pipeline_approval_rejected(mocker):
    # Mock scanner to pass
    mock_scanner = MagicMock()
    mock_report = MagicMock()
    mock_report.posture_score = 90
    mock_scanner.scan.return_value = mock_report
    
    mock_estimator = MagicMock()
    mock_cost = MagicMock()
    mock_cost.total_monthly_usd = 100.0
    mock_estimator.estimate_costs.return_value = mock_cost
    
    pipeline = GuidedPipeline(scanner=mock_scanner, estimator=mock_estimator)
    
    # Prompt func returns False
    state = pipeline.run("order-service", "scale up", prompt_func=lambda msg: False)
    
    assert state.policy_passed is True
    assert state.approved is False
    
def test_pipeline_success(mocker):
    mock_scanner = MagicMock()
    mock_report = MagicMock()
    mock_report.posture_score = 90
    mock_scanner.scan.return_value = mock_report
    
    mock_estimator = MagicMock()
    mock_cost = MagicMock()
    mock_cost.total_monthly_usd = 100.0
    mock_estimator.estimate_costs.return_value = mock_cost
    
    pipeline = GuidedPipeline(scanner=mock_scanner, estimator=mock_estimator)
    
    state = pipeline.run("order-service", "scale up", prompt_func=lambda msg: True)
    
    assert state.policy_passed is True
    assert state.approved is True
    assert state.cost_delta == 100.0
