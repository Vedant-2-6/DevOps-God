"""
Chaos Experiments: Defines resilience fault-injection scenarios.
"""
from enum import Enum
from typing import Dict, Any
from pydantic import BaseModel

class ExperimentType(str, Enum):
    POD_KILLER = "POD_KILLER"
    LATENCY_INJECTION = "LATENCY_INJECTION"
    CPU_STRESS = "CPU_STRESS"
    MEMORY_OOM = "MEMORY_OOM"
    NETWORK_PARTITION = "NETWORK_PARTITION"

class ChaosExperiment(BaseModel):
    id: str
    name: str
    experiment_type: ExperimentType
    target_service: str
    target_namespace: str = "production"
    duration_seconds: int = 30
    parameters: Dict[str, Any] = {}
    hypothesis: str
    safety_rollback_enabled: bool = True
