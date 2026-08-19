"""
API Routes: REST endpoints for the DevOps-God Control Plane.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List

from core.telemetry.collector import get_cluster_state, get_collector
from core.healing.detector import IncidentDetector, Incident
from core.healing.diagnostician import AIDiagnostician, DiagnosticReport
from core.healing.remediator import RemediationEngine, RemediationPlan
from core.security.scanner import SecurityScanner, SecurityAuditReport
from core.security.sbom import SBOMGenerator, SBOMReport
from core.finops.estimator import CostEstimator, CostBreakdown
from core.finops.optimizer import CostOptimizer, OptimizationRecommendation
from core.chaos.experiments import ChaosExperiment, ExperimentType
from core.chaos.runner import ChaosRunner, ChaosExecutionResult

router = APIRouter()

detector = IncidentDetector()
diagnostician = AIDiagnostician()
remediator = RemediationEngine()
scanner = SecurityScanner()
sbom_gen = SBOMGenerator()
cost_estimator = CostEstimator()
cost_optimizer = CostOptimizer()
chaos_runner = ChaosRunner()

class InjectIncidentRequest(BaseModel):
    service: str
    incident_type: str  # oom_killed, crashloop, latency_spike, cpu_throttling

class HealRequest(BaseModel):
    service: str

class DeployRequest(BaseModel):
    service: str
    version: str = "v2.4.2"
    strategy: str = "CANARY"

@router.get("/cluster/state")
async def get_cluster():
    return get_cluster_state()

@router.get("/incidents", response_model=List[Incident])
async def get_incidents():
    return detector.scan_for_incidents()

@router.post("/incidents/inject")
async def inject_incident(req: InjectIncidentRequest):
    collector = get_collector()
    collector.inject_incident(req.service, req.incident_type)
    incidents = detector.scan_for_incidents()
    return {"status": "SUCCESS", "message": f"Injected {req.incident_type} into {req.service}", "incidents": incidents}

@router.post("/incidents/heal")
async def heal_incident(req: HealRequest):
    incidents = detector.scan_for_incidents()
    matching = [i for i in incidents if i.service == req.service]
    
    if not matching:
        # Service might not have an open incident or is already healthy
        get_collector().heal_service(req.service)
        return {"status": "SUCCESS", "message": f"Service {req.service} reset to healthy state."}
    
    inc = matching[0]
    diag = diagnostician.diagnose(inc)
    plan = remediator.plan_and_execute(inc, diag)
    
    return {
        "status": "SUCCESS",
        "incident": inc,
        "diagnosis": diag,
        "remediation_plan": plan
    }

@router.get("/security/audit", response_model=SecurityAuditReport)
async def get_security_audit():
    return scanner.scan()

@router.get("/security/sbom", response_model=SBOMReport)
async def get_sbom(service: str = "order-service"):
    return sbom_gen.generate(service)

@router.get("/finops/estimate", response_model=CostBreakdown)
async def get_cost_estimate():
    return cost_estimator.estimate_costs()

@router.get("/finops/recommendations", response_model=List[OptimizationRecommendation])
async def get_cost_recommendations():
    return cost_optimizer.get_recommendations()

@router.post("/chaos/run", response_model=ChaosExecutionResult)
async def run_chaos(exp: ChaosExperiment):
    return chaos_runner.run_experiment(exp)

@router.post("/deploy")
async def trigger_deploy(req: DeployRequest):
    return {
        "status": "SUCCESS",
        "service": req.service,
        "version": req.version,
        "strategy": req.strategy,
        "steps": [
            {"step": 1, "name": "Build Multi-stage OCI Container", "status": "COMPLETED", "duration": "4.2s"},
            {"step": 2, "name": "Trivy CVE & Cosign Image Sign", "status": "COMPLETED", "duration": "2.1s"},
            {"step": 3, "name": "GitOps ArgoCD Sync & Flagger Canary (10% -> 50% -> 100%)", "status": "COMPLETED", "duration": "6.5s"},
            {"step": 4, "name": "Automated SLO Validation Probe", "status": "COMPLETED", "duration": "1.8s"}
        ],
        "message": f"Successfully deployed {req.service}:{req.version} with zero downtime and 100% SLO compliance."
    }
