"""
Architecture Models: Data structures for cloud tiers, pricing, service components, and diagrams.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class CloudServiceItem(BaseModel):
    category: str       # Ingress / Compute / Database / Cache / Storage / Security / Monitoring
    service_name: str   # e.g., "Amazon EKS", "Azure App Service", "Cloud Run"
    tier_spec: str      # e.g., "Multi-AZ 3 Nodes (m6i.large)", "P1v2 Linux", "Burstable B1ms"
    purpose: str        # e.g., "Scalable container microservices execution"
    monthly_cost_usd: float


class ArchitectureOption(BaseModel):
    cloud_provider: str         # aws, azure, gcp, oci, k8s
    tier_name: str              # enterprise, growth, budget
    title: str                  # e.g. "Enterprise Maximum Scalability & High Availability"
    badge: str                  # e.g. "99.99% SLA • Multi-AZ • Disaster Recovery"
    estimated_monthly_cost_min: float
    estimated_monthly_cost_max: float
    max_concurrent_users: str   # e.g. "50,000+ concurrent requests/sec"
    sla: str                    # e.g. "99.99%"
    rto_rpo: str                # e.g. "RTO < 5m, RPO < 1m"
    summary: str
    services: List[CloudServiceItem]
    mermaid_diagram: str
    pros: List[str]
    cons: List[str]
    best_for: str


from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState


class ArchitecturePlan(BaseModel):
    project_name: str
    detected_frameworks: Dict[str, str] = {}
    fingerprint: Optional[CodebaseFingerprint] = None
    tuning_state: Optional[TuningState] = None
    options: Dict[str, ArchitectureOption]  # "enterprise", "growth", "budget"
    recommended_tier: str = "growth"


class ArchitectureReport(BaseModel):
    project_name: str
    cloud_provider: str
    selected_tier: str
    total_monthly_cost: float
    sla: str
    files_generated: List[str]
    report_file_path: str
