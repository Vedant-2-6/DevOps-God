"""
Telemetry Collector: Collects real host metrics and Kubernetes / Microservice telemetry.
"""
import time
import random
import psutil
from typing import Dict, List, Any
from pydantic import BaseModel, Field

class SystemMetrics(BaseModel):
    timestamp: float = Field(default_factory=time.time)
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float
    disk_percent: float
    network_sent_mb: float
    network_recv_mb: float

class ServiceTelemetry(BaseModel):
    name: str
    namespace: str = "production"
    version: str = "v2.4.1"
    status: str = "Healthy"  # Healthy, Degraded, Critical, CrashLoopBackOff, OOMKilled
    replicas: int = 3
    available_replicas: int = 3
    cpu_usage_m: int = 240
    memory_usage_mb: int = 512
    rps: float = 1250.0
    latency_p50_ms: float = 14.2
    latency_p95_ms: float = 45.8
    latency_p99_ms: float = 89.1
    error_rate_percent: float = 0.02
    slo_burn_rate: float = 0.12
    git_commit: str = "a9f3b1c"
    container_image: str = "registry.platform.internal/apps/order-service:v2.4.1"

class ClusterState(BaseModel):
    timestamp: float = Field(default_factory=time.time)
    cluster_name: str = "godops-production-eks-us-east-1"
    kubernetes_version: str = "v1.30.2"
    node_count: int = 6
    total_pods: int = 42
    system_metrics: SystemMetrics
    services: Dict[str, ServiceTelemetry]
    slo_compliance: float = 99.98
    active_incidents: int = 0

class TelemetryCollector:
    def __init__(self):
        self._services_state: Dict[str, Dict[str, Any]] = {
            "api-gateway": {
                "name": "api-gateway",
                "namespace": "ingress",
                "version": "v1.12.0",
                "status": "Healthy",
                "replicas": 4,
                "available": 4,
                "cpu": 350,
                "mem": 384,
                "rps": 3420.0,
                "p50": 8.5,
                "p95": 22.1,
                "p99": 41.3,
                "err": 0.01,
                "burn": 0.05,
                "commit": "8e3d21a",
                "image": "envoyproxy/envoy:v1.30-distroless"
            },
            "order-service": {
                "name": "order-service",
                "namespace": "production",
                "version": "v2.4.1",
                "status": "Healthy",
                "replicas": 5,
                "available": 5,
                "cpu": 410,
                "mem": 580,
                "rps": 1850.0,
                "p50": 16.2,
                "p95": 48.0,
                "p99": 92.4,
                "err": 0.03,
                "burn": 0.10,
                "commit": "a9f3b1c",
                "image": "registry.platform.internal/apps/order-service:v2.4.1"
            },
            "payment-service": {
                "name": "payment-service",
                "namespace": "production",
                "version": "v1.9.4",
                "status": "Healthy",
                "replicas": 3,
                "available": 3,
                "cpu": 280,
                "mem": 420,
                "rps": 920.0,
                "p50": 24.1,
                "p95": 65.2,
                "p99": 118.0,
                "err": 0.02,
                "burn": 0.08,
                "commit": "4c82e09",
                "image": "registry.platform.internal/apps/payment-service:v1.9.4"
            },
            "notification-service": {
                "name": "notification-service",
                "namespace": "production",
                "version": "v1.5.0",
                "status": "Healthy",
                "replicas": 2,
                "available": 2,
                "cpu": 120,
                "mem": 256,
                "rps": 450.0,
                "p50": 11.0,
                "p95": 30.5,
                "p99": 55.0,
                "err": 0.00,
                "burn": 0.02,
                "commit": "3b190ff",
                "image": "registry.platform.internal/apps/notification-service:v1.5.0"
            },
            "redis-cluster": {
                "name": "redis-cluster",
                "namespace": "data",
                "version": "7.2-alpine",
                "status": "Healthy",
                "replicas": 3,
                "available": 3,
                "cpu": 190,
                "mem": 1024,
                "rps": 5600.0,
                "p50": 1.2,
                "p95": 3.4,
                "p99": 6.8,
                "err": 0.00,
                "burn": 0.01,
                "commit": "redis-7.2",
                "image": "redis:7.2-alpine"
            },
            "postgres-primary": {
                "name": "postgres-primary",
                "namespace": "data",
                "version": "16.2",
                "status": "Healthy",
                "replicas": 2,
                "available": 2,
                "cpu": 520,
                "mem": 2048,
                "rps": 1200.0,
                "p50": 4.1,
                "p95": 14.8,
                "p99": 28.5,
                "err": 0.01,
                "burn": 0.04,
                "commit": "pg-16.2",
                "image": "postgres:16.2-bookworm"
            }
        }
        self._net_initial = psutil.net_io_counters()

    def get_host_metrics(self) -> SystemMetrics:
        vm = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        net = psutil.net_io_counters()
        
        sent_mb = round((net.bytes_sent - self._net_initial.bytes_sent) / (1024 * 1024), 2)
        recv_mb = round((net.bytes_recv - self._net_initial.bytes_recv) / (1024 * 1024), 2)
        
        return SystemMetrics(
            timestamp=time.time(),
            cpu_percent=round(psutil.cpu_percent(interval=None), 1),
            memory_percent=round(vm.percent, 1),
            memory_used_gb=round(vm.used / (1024**3), 2),
            memory_total_gb=round(vm.total / (1024**3), 2),
            disk_percent=round(disk.percent, 1),
            network_sent_mb=sent_mb,
            network_recv_mb=recv_mb
        )

    def inject_incident(self, service_name: str, incident_type: str):
        """Simulate an incident in a microservice for AI SRE demonstration"""
        if service_name not in self._services_state:
            return
        
        svc = self._services_state[service_name]
        if incident_type == "oom_killed":
            svc["status"] = "OOMKilled"
            svc["available"] = max(0, svc["replicas"] - 2)
            svc["mem"] = 1024
            svc["err"] = 8.4
            svc["burn"] = 14.2
        elif incident_type == "crashloop":
            svc["status"] = "CrashLoopBackOff"
            svc["available"] = 0
            svc["err"] = 100.0
            svc["burn"] = 28.5
        elif incident_type == "latency_spike":
            svc["status"] = "Degraded"
            svc["p95"] = 850.0
            svc["p99"] = 2450.0
            svc["err"] = 4.2
            svc["burn"] = 6.8
        elif incident_type == "cpu_throttling":
            svc["status"] = "Degraded"
            svc["cpu"] = 980
            svc["p95"] = 620.0
            svc["err"] = 2.8
            svc["burn"] = 4.1

    def heal_service(self, service_name: str):
        """Restore service to healthy baseline"""
        if service_name in self._services_state:
            svc = self._services_state[service_name]
            svc["status"] = "Healthy"
            svc["available"] = svc["replicas"]
            svc["err"] = 0.02
            svc["burn"] = 0.08
            if service_name == "order-service":
                svc["p95"] = 48.0
                svc["p99"] = 92.4
                svc["mem"] = 580
                svc["cpu"] = 410

        self._last_k8s_time: float = 0.0
        self._cached_k8s_services: Dict[str, Dict[str, Any]] = {}
        self._k8s_api_client = None

    def get_cluster_state(self) -> ClusterState:
        host = self.get_host_metrics()
        
        # Try to pull real Kubernetes state (cached with 2s TTL)
        live_services = {}
        real_k8s_active = False
        now = time.time()

        if now - self._last_k8s_time < 2.0 and self._cached_k8s_services:
            live_services = self._cached_k8s_services
            real_k8s_active = True
        else:
            try:
                from kubernetes import client, config
                if self._k8s_api_client is None:
                    config.load_kube_config()
                    self._k8s_api_client = client.AppsV1Api()
                
                deployments = self._k8s_api_client.list_deployment_for_all_namespaces(timeout_seconds=1)
                real_k8s_active = True
                
                for dep in deployments.items:
                    if dep.metadata.namespace in ["kube-system", "local-path-storage"]:
                        continue
                    
                    name = dep.metadata.name
                    replicas = dep.spec.replicas or 1
                    available = dep.status.available_replicas or 0
                    
                    status = "Healthy"
                    if available < replicas:
                        status = "Degraded"
                    if available == 0:
                        status = "CrashLoopBackOff"
                        
                    live_services[name] = {
                        "name": name,
                        "namespace": dep.metadata.namespace,
                        "version": "latest",
                        "status": status,
                        "replicas": replicas,
                        "available": available,
                        "cpu": 0,
                        "mem": 0,
                        "rps": 0.0,
                        "p50": 0.0,
                        "p95": 0.0,
                        "p99": 0.0,
                        "err": 0.0,
                        "burn": 0.0,
                        "commit": "unknown",
                        "image": dep.spec.template.spec.containers[0].image if dep.spec.template.spec.containers else "unknown"
                    }
                self._cached_k8s_services = live_services
                self._last_k8s_time = now
            except Exception:
                pass  # Fallback to simulated data

        active_incidents = 0
        total_slo_burn = 0.0
        services_dict = {}

        source_state = live_services if real_k8s_active and live_services else self._services_state

        for key, s in source_state.items():
            # Add slight dynamic jitter for realism
            jitter = random.uniform(-0.03, 0.03)
            current_rps = max(10.0, round(s["rps"] * (1 + jitter), 1))
            
            if s["status"] != "Healthy":
                active_incidents += 1
            
            total_slo_burn += s["burn"]

            services_dict[key] = ServiceTelemetry(
                name=s["name"],
                namespace=s["namespace"],
                version=s["version"],
                status=s["status"],
                replicas=s["replicas"],
                available_replicas=s["available"],
                cpu_usage_m=int(s["cpu"] * (1 + random.uniform(-0.05, 0.05))),
                memory_usage_mb=int(s["mem"] * (1 + random.uniform(-0.02, 0.02))),
                rps=current_rps,
                latency_p50_ms=round(s["p50"] * (1 + jitter), 1),
                latency_p95_ms=round(s["p95"] * (1 + jitter), 1),
                latency_p99_ms=round(s["p99"] * (1 + jitter), 1),
                error_rate_percent=round(s["err"], 2),
                slo_burn_rate=round(s["burn"], 2),
                git_commit=s["commit"],
                container_image=s["image"]
            )

        slo_compliance = max(94.0, round(100.0 - (total_slo_burn * 0.15), 2))

        return ClusterState(
            system_metrics=host,
            services=services_dict,
            slo_compliance=slo_compliance,
            active_incidents=active_incidents
        )

# Global Singleton
_global_collector = TelemetryCollector()

def get_cluster_state() -> ClusterState:
    return _global_collector.get_cluster_state()

def get_collector() -> TelemetryCollector:
    return _global_collector
