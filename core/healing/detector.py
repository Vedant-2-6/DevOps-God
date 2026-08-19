"""
Incident Detector: Real-time anomaly detection and SLO breach evaluation.
"""
import time
import uuid
from typing import List, Optional
from pydantic import BaseModel, Field
from core.config import settings
from ..telemetry.collector import get_cluster_state, ServiceTelemetry

class Incident(BaseModel):
    id: str = Field(default_factory=lambda: f"INC-{uuid.uuid4().hex[:6].upper()}")
    timestamp: float = Field(default_factory=time.time)
    service: str
    severity: str  # P1-Critical, P2-High, P3-Medium, P4-Low
    incident_type: str  # OOMKilled, CrashLoopBackOff, LatencySpike, High5xxRate, DriftDetected
    title: str
    description: str
    metrics_snapshot: dict
    status: str = "OPEN"  # OPEN, INVESTIGATING, MITIGATING, RESOLVED

class IncidentDetector:
    def __init__(self):
        self._incidents: List[Incident] = []

    def scan_for_incidents(self) -> List[Incident]:
        cluster = get_cluster_state()
        new_incidents = []

        for name, svc in cluster.services.items():
            # Check 1: Pod status
            if svc.status == "OOMKilled":
                inc = Incident(
                    service=name,
                    severity="P1-Critical",
                    incident_type="OOMKilled",
                    title=f"Service {name} Pods OOMKilled (Out Of Memory)",
                    description=f"{svc.replicas - svc.available_replicas} pod(s) terminated due to exceeding memory limit of 512Mi. Memory spiked to {svc.memory_usage_mb}MB.",
                    metrics_snapshot={
                        "memory_mb": svc.memory_usage_mb,
                        "cpu_m": svc.cpu_usage_m,
                        "error_rate": svc.error_rate_percent,
                        "burn_rate": svc.slo_burn_rate
                    }
                )
                new_incidents.append(inc)

            elif svc.status == "CrashLoopBackOff":
                inc = Incident(
                    service=name,
                    severity="P1-Critical",
                    incident_type="CrashLoopBackOff",
                    title=f"Service {name} in CrashLoopBackOff",
                    description=f"Container failing health checks repeatedly on startup. Exit Code 137 / Unhandled Exception in {svc.version}.",
                    metrics_snapshot={
                        "available_replicas": svc.available_replicas,
                        "error_rate": svc.error_rate_percent,
                        "burn_rate": svc.slo_burn_rate
                    }
                )
                new_incidents.append(inc)

            # Check 2: High Latency
            elif svc.latency_p95_ms > settings.latency_threshold_ms:
                inc = Incident(
                    service=name,
                    severity="P2-High",
                    incident_type="LatencySpike",
                    title=f"Service {name} p95 Latency Degradation ({svc.latency_p95_ms}ms)",
                    description=f"Latency breached SLO threshold ({settings.latency_threshold_ms}ms). p99 reached {svc.latency_p99_ms}ms with {svc.rps} RPS load.",
                    metrics_snapshot={
                        "p50_ms": svc.latency_p50_ms,
                        "p95_ms": svc.latency_p95_ms,
                        "p99_ms": svc.latency_p99_ms,
                        "rps": svc.rps
                    }
                )
                new_incidents.append(inc)

            # Check 3: High 5xx Error Rate
            elif svc.error_rate_percent > settings.error_rate_threshold_percent:
                inc = Incident(
                    service=name,
                    severity="P2-High",
                    incident_type="High5xxRate",
                    title=f"Service {name} High HTTP 5xx Error Rate ({svc.error_rate_percent}%)",
                    description=f"HTTP 500/503 responses exceeded {settings.error_rate_threshold_percent}% SLO error budget limit.",
                    metrics_snapshot={
                        "error_rate": svc.error_rate_percent,
                        "slo_burn_rate": svc.slo_burn_rate
                    }
                )
                new_incidents.append(inc)

        self._incidents = new_incidents
        return self._incidents

    def get_all_incidents(self) -> List[Incident]:
        return self._incidents
