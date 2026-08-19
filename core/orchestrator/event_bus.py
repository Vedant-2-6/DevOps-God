from typing import Dict, Any
from rich.console import Console
from core.healing.detector import Incident
from core.healing.diagnostician import AIDiagnostician
from core.pipeline.guided import GuidedPipeline
from core.security.scanner import SecurityScanner
from core.finops.estimator import CostEstimator
from core.config import settings
from core.utils.logger import audit_logger

console = Console()

class OrchestratorBus:
    def __init__(self):
        self.diagnostician = AIDiagnostician()
        self.pipeline = GuidedPipeline(SecurityScanner(), CostEstimator())
        
    def process_alert(self, alert_payload: Dict[str, Any]) -> str:
        """Entrypoint for observability webhooks (e.g. from Prometheus)"""
        alert_name = alert_payload.get('alertname')
        console.print(f"[bold magenta]Orchestrator Received Alert:[/bold magenta] {alert_name}")
        audit_logger.info(f"Orchestrator received alert: {alert_name}")
        
        # 1. Map to Incident
        incident = Incident(
            service=alert_payload.get("service", "unknown"),
            severity=alert_payload.get("severity", "P2-High"),
            incident_type=alert_payload.get("type", "Unknown"),
            title=alert_payload.get("alertname", "Unknown Alert"),
            description=alert_payload.get("description", ""),
            metrics_snapshot=alert_payload.get("metrics", {})
        )
        
        # 2. Diagnose
        console.print("[bold magenta]Orchestrator Routing to AI Diagnostician...[/bold magenta]")
        report = self.diagnostician.diagnose(incident)
        
        # 3. Formulate Proposed Change
        change = f"Apply fix for {report.root_cause_summary}: {report.suggested_fix}"
        
        # 4. Route to Pipeline
        console.print("[bold magenta]Orchestrator Triggering Guided Pipeline...[/bold magenta]")
        
        # Auto-approve if high confidence and non-destructive.
        auto_approve = report.confidence_score > settings.auto_approve_confidence
        
        def approve_func(msg):
            if auto_approve:
                console.print(f"🤖 Auto-approved by Orchestrator (confidence: {report.confidence_score})")
                audit_logger.info(f"Auto-approved orchestration for {incident.service} (score {report.confidence_score})")
                return True
            return False
            
        state = self.pipeline.run(alert_payload.get("service", "unknown"), change, approve_func)
        
        if state.approved and state.policy_passed:
            return "Orchestration Complete: Incident Auto-Remediated"
        else:
            return "Orchestration Halted: Policy failure or low confidence rejection"
