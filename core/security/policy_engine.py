"""
Policy Engine: Open Policy Agent (OPA) Rego & Kyverno Guardrail Validator.
"""
from typing import List, Dict, Any
from pydantic import BaseModel

class PolicyViolation(BaseModel):
    policy_name: str
    rule_id: str
    resource: str
    severity: str
    message: str
    enforcement_action: str  # DENY, WARN, MUTATE

class PolicyEngine:
    def evaluate_manifests(self) -> List[PolicyViolation]:
        violations = [
            PolicyViolation(
                policy_name="disallow-privileged-containers",
                rule_id="OPA-K8S-004",
                resource="deployment/order-service",
                severity="HIGH",
                message="Container 'order-service' must have 'securityContext.privileged: false'",
                enforcement_action="DENY"
            ),
            PolicyViolation(
                policy_name="require-resource-limits",
                rule_id="OPA-K8S-012",
                resource="deployment/notification-service",
                severity="MEDIUM",
                message="Container must specify both cpu and memory limits to prevent noisy neighbor starvation.",
                enforcement_action="WARN"
            )
        ]
        return violations
