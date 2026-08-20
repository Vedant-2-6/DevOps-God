"""
Tests for the ChatOps webhook receiver using FastAPI TestClient.
All OrchestratorBus calls are mocked so no real Docker/K8s needed.
"""
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from core.server.webhook_receiver import app, _approvals, _alert_history


@pytest.fixture(autouse=True)
def clear_state():
    """Reset shared state between tests."""
    _approvals.clear()
    _alert_history.clear()
    yield


client = TestClient(app)


# ---------------------------------------------------------------------------
# Health & Status
# ---------------------------------------------------------------------------

def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_status_empty():
    resp = client.get("/status")
    assert resp.status_code == 200
    assert resp.json()["pending_approvals"] == 0


# ---------------------------------------------------------------------------
# Prometheus webhook
# ---------------------------------------------------------------------------

def test_prometheus_webhook_firing():
    payload = {
        "version": "4",
        "status": "firing",
        "alerts": [
            {
                "status": "firing",
                "labels": {
                    "alertname": "HighMemoryUsage",
                    "service": "auth-api",
                    "severity": "P2-High",
                },
                "annotations": {"summary": "Auth API memory spike"},
                "generatorURL": "",
            }
        ],
    }

    with patch(
        "core.server.webhook_receiver._process_alert_background",
        new_callable=lambda: lambda *a, **kw: None,
    ):
        resp = client.post("/webhooks/prometheus", json=payload)

    assert resp.status_code == 200
    assert resp.json()["ack"] is True
    assert resp.json()["queued"] == 1
    assert len(_alert_history) == 1
    assert _alert_history[0]["alertname"] == "HighMemoryUsage"


def test_prometheus_webhook_resolved_skipped():
    """Resolved alerts should not be queued."""
    payload = {
        "status": "resolved",
        "alerts": [{"status": "resolved", "labels": {"alertname": "Foo"}, "generatorURL": ""}],
    }
    resp = client.post("/webhooks/prometheus", json=payload)
    assert resp.status_code == 200
    assert len(_alert_history) == 0


# ---------------------------------------------------------------------------
# Approval API
# ---------------------------------------------------------------------------

def test_create_and_get_approval():
    resp = client.post("/approvals", params={"service": "payments", "change": "Increase replica count"})
    assert resp.status_code == 200
    req_id = resp.json()["id"]

    resp2 = client.get(f"/approvals/{req_id}")
    assert resp2.status_code == 200
    assert resp2.json()["status"] == "pending"
    assert resp2.json()["service"] == "payments"


def test_get_nonexistent_approval():
    resp = client.get("/approvals/does-not-exist")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Slack webhook
# ---------------------------------------------------------------------------

def test_slack_status_no_pending():
    form_data = {"text": "status"}
    resp = client.post("/webhooks/slack", data=form_data)
    assert resp.status_code == 200
    assert "No pending" in resp.json()["text"]


def test_slack_approve_flow():
    # Create a pending approval first
    create_resp = client.post("/approvals", params={"service": "checkout", "change": "Scale to 5 replicas"})
    req_id = create_resp.json()["id"]

    # Approve via Slack using first 8 chars of ID
    form_data = {"text": f"approve {req_id[:8]}"}
    resp = client.post("/webhooks/slack", data=form_data)
    assert resp.status_code == 200
    assert "Approved" in resp.json()["text"] or "approved" in resp.json()["text"]

    # Verify state updated
    get_resp = client.get(f"/approvals/{req_id}")
    assert get_resp.json()["status"] == "approved"


def test_slack_reject_flow():
    create_resp = client.post("/approvals", params={"service": "api-gw", "change": "Enable mTLS"})
    req_id = create_resp.json()["id"]

    form_data = {"text": f"reject {req_id[:8]}"}
    resp = client.post("/webhooks/slack", data=form_data)
    assert resp.status_code == 200

    get_resp = client.get(f"/approvals/{req_id}")
    assert get_resp.json()["status"] == "rejected"


def test_slack_unknown_command():
    resp = client.post("/webhooks/slack", data={"text": "invalid-command"})
    assert resp.status_code == 200
    assert "Unknown" in resp.json()["text"]
