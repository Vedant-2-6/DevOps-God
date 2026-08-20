"""
ChatOps Webhook Receiver — FastAPI app that accepts:
  POST /webhooks/prometheus   Prometheus AlertManager payloads
  POST /webhooks/slack        Slack slash-command for manual pipeline approvals
  GET  /health                liveness probe
  GET  /status                current incident + pipeline queue summary

The Prometheus handler routes straight into OrchestratorBus.
The Slack handler translates "approve <id>" / "reject <id>" commands into
pipeline decisions queued in an in-memory registry.
"""
import uuid
import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from core.utils.logger import audit_logger
from core.config import settings

app = FastAPI(
    title="DevOps-God ChatOps Gateway",
    description="Webhook receiver for Prometheus alerts and Slack ChatOps pipeline approvals.",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# In-memory state (sufficient for a local SRE workstation; swap for Redis in prod)
# ---------------------------------------------------------------------------

class PipelineApprovalRequest(BaseModel):
    id: str
    service: str
    change: str
    created_at: str
    status: str = "pending"   # pending | approved | rejected


_approvals: Dict[str, PipelineApprovalRequest] = {}
_alert_history: List[Dict] = []


# ---------------------------------------------------------------------------
# Prometheus AlertManager schema
# ---------------------------------------------------------------------------

class AlertmanagerAlert(BaseModel):
    status: str            # "firing" | "resolved"
    labels: Dict[str, str]
    annotations: Dict[str, str] = {}
    generatorURL: str = ""


class AlertmanagerPayload(BaseModel):
    version: str = "4"
    groupKey: str = ""
    status: str
    receiver: str = ""
    alerts: List[AlertmanagerAlert]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health", tags=["ops"])
async def health():
    return {"status": "ok", "service": "devops-god-chatops-gateway"}


@app.get("/status", tags=["ops"])
async def status_summary():
    pending = [a for a in _approvals.values() if a.status == "pending"]
    return {
        "pending_approvals": len(pending),
        "total_alerts_received": len(_alert_history),
        "approvals": [a.model_dump() for a in pending],
    }


@app.post("/webhooks/prometheus", tags=["webhooks"])
async def prometheus_webhook(payload: AlertmanagerPayload, background: BackgroundTasks):
    """
    Accept AlertManager webhook; route each firing alert through OrchestratorBus
    in the background so the HTTP response returns immediately (200 ACK).
    """
    for alert in payload.alerts:
        if alert.status != "firing":
            continue

        alert_payload = {
            "alertname": alert.labels.get("alertname", "Unknown"),
            "service":   alert.labels.get("service", alert.labels.get("job", "unknown")),
            "severity":  alert.labels.get("severity", "P2-High"),
            "type":      alert.labels.get("alertname", "Unknown"),
            "description": alert.annotations.get("summary", alert.annotations.get("description", "")),
            "metrics":   dict(alert.labels),
        }

        _alert_history.append({**alert_payload, "received_at": datetime.now(timezone.utc).isoformat()})
        audit_logger.info(f"[ChatOps] Prometheus alert received: {alert_payload['alertname']}")

        background.add_task(_process_alert_background, alert_payload)

    return JSONResponse({"ack": True, "queued": len(payload.alerts)})


@app.post("/webhooks/slack", tags=["webhooks"])
async def slack_webhook(request: Request):
    """
    Accept Slack slash-command payloads.
    Usage:
      /devops approve <request-id>
      /devops reject <request-id>
      /devops status
    """
    form = await request.form()
    text = str(form.get("text", "")).strip()
    parts = text.split()

    if not parts:
        return _slack_response("Usage: `/devops approve|reject <id>` or `/devops status`")

    cmd = parts[0].lower()

    if cmd == "status":
        pending = [a for a in _approvals.values() if a.status == "pending"]
        if not pending:
            return _slack_response("✅ No pending pipeline approvals.")
        lines = "\n".join(
            f"• `{a.id[:8]}` | *{a.service}* → {a.change}"
            for a in pending
        )
        return _slack_response(f"*Pending Approvals ({len(pending)}):*\n{lines}")

    if cmd in ("approve", "reject") and len(parts) >= 2:
        req_id_prefix = parts[1].lower()
        matched = [
            a for a in _approvals.values()
            if a.id.lower().startswith(req_id_prefix) and a.status == "pending"
        ]
        if not matched:
            return _slack_response(f"❌ No pending approval found matching `{req_id_prefix}`")

        approval = matched[0]
        approval.status = "approved" if cmd == "approve" else "rejected"
        audit_logger.info(f"[ChatOps] Slack {cmd}d pipeline request {approval.id} for {approval.service}")
        emoji = "✅" if cmd == "approve" else "🚫"
        return _slack_response(
            f"{emoji} *{cmd.title()}d* pipeline change for *{approval.service}*:\n> {approval.change}"
        )

    return _slack_response("Unknown command. Try `/devops approve <id>`, `/devops reject <id>`, or `/devops status`.")


@app.post("/approvals", tags=["pipeline"])
async def create_approval_request(service: str, change: str):
    """
    Register a new pipeline approval request (called internally by GuidedPipeline
    when running in remote-approval mode).
    """
    req = PipelineApprovalRequest(
        id=str(uuid.uuid4()),
        service=service,
        change=change,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    _approvals[req.id] = req
    audit_logger.info(f"[ChatOps] Approval request created: {req.id} for {service}")
    return req


@app.get("/approvals/{request_id}", tags=["pipeline"])
async def get_approval_status(request_id: str):
    """Poll for approval decision (used by GuidedPipeline waiting for human response)."""
    req = _approvals.get(request_id)
    if not req:
        raise HTTPException(404, f"Approval request {request_id} not found")
    return req


# ---------------------------------------------------------------------------
# Background task
# ---------------------------------------------------------------------------

async def _process_alert_background(alert_payload: Dict[str, Any]):
    """Run OrchestratorBus in asyncio context (non-blocking from API thread)."""
    try:
        from core.orchestrator.event_bus import OrchestratorBus
        bus = OrchestratorBus()
        result = bus.process_alert(alert_payload)
        audit_logger.info(f"[ChatOps] OrchestratorBus result: {result}")
    except Exception as exc:
        audit_logger.error(f"[ChatOps] OrchestratorBus error: {exc}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _slack_response(text: str) -> Dict:
    return {"response_type": "in_channel", "text": text}
