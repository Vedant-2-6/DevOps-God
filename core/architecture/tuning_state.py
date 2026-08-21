from typing import Optional, List
from pydantic import BaseModel, Field

class TuningState(BaseModel):
    # Phase 2: Compute
    compute_model: str = Field(default="container_app", description="vm, vmss, app_service, container_app, aks")
    compute_scaling: str = Field(default="standard", description="burstable, standard, ha, custom")
    compute_min_instances: int = 1
    compute_max_instances: int = 10
    compute_target_cpu_pct: int = 75
    compute_vcpu: float = 0.5
    compute_memory_mb: int = 1024

    # Phase 3: Frontend
    frontend_hosting: str = Field(default="storage_cdn", description="swa, storage_cdn, container_app, app_service, front_door, none")
    frontend_cdn_enabled: bool = True
    frontend_custom_domain: Optional[str] = None

    # Phase 4: Network & Edge
    lb_type: str = Field(default="alb", description="alb, nlb, both")
    ssl_mode: str = Field(default="terminate", description="terminate, end_to_end, passthrough")
    ssl_cert_mode: str = Field(default="managed", description="managed, lets_encrypt, custom")
    waf_enabled: bool = False
    waf_mode: str = Field(default="detection", description="detection, prevention")
    ddos_protection: str = Field(default="basic", description="basic, standard, none")
    lb_sticky_sessions: bool = False

    # Phase 5: Database & Cache
    db_service: Optional[str] = None
    db_ha_mode: str = Field(default="zone_redundant", description="zone_redundant, same_zone, none")
    db_read_replicas: int = 0
    db_backup_days: int = 7
    db_private_endpoint: bool = True
    db_ssl_required: bool = True
    db_replication_mode: str = Field(default="replica_set", description="standalone, replica_set, sharded")
    
    cache_service: Optional[str] = None
    cache_persistence: str = Field(default="none", description="none, rdb, aof")
    cache_eviction: str = Field(default="allkeys-lru", description="allkeys-lru, volatile-lru, noeviction")
    cache_private_endpoint: bool = True

    # Phase 6: Storage
    storage_service: Optional[str] = None
    storage_tier: str = Field(default="hot", description="hot, cool, archive, intelligent")
    storage_blob_type: str = Field(default="block", description="block, append, page, file_share")
    storage_versioning: bool = False
    storage_soft_delete_days: int = 7
    storage_network_mode: str = Field(default="private_endpoint", description="private_endpoint, vnet_firewall, public")
    storage_public_access_level: str = Field(default="private", description="blob, container, private")
    storage_cdn_enabled: bool = False
    storage_lifecycle_enabled: bool = False
    storage_lifecycle_cool_days: int = 30
    storage_lifecycle_archive_days: int = 90
    storage_lifecycle_delete_days: int = 365

    # Phase 7: Message Queue
    queue_service: Optional[str] = None
    queue_delivery: str = Field(default="at_least_once", description="at_least_once, exactly_once")
    queue_dlq_enabled: bool = False
    queue_retention_days: int = 7
    queue_worker_scaling: str = Field(default="keda", description="keda, fixed")
    queue_visibility_timeout_s: int = 30

    # Phase 8: Security & Topology
    network_topology: str = Field(default="single_vnet", description="single_vnet, hub_spoke, flat")
    secrets_management: str = Field(default="key_vault", description="key_vault, k8s_secrets, env_vars")
    identity_mode: str = Field(default="managed_identity", description="managed_identity, service_principal, connection_string")
    bastion_enabled: bool = False
    private_dns_zones: List[str] = []

    # Phase 9: Monitoring
    monitoring_stack: str = Field(default="cloud_native", description="cloud_native, prometheus_grafana, datadog")
    alerting_mode: str = Field(default="none", description="email, webhook, none")
    sla_dashboard: bool = False
