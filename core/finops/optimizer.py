"""
Cost Optimizer: Rightsizing recommendations, idle resource detection, and spot migration.
"""
from typing import List
from pydantic import BaseModel

class OptimizationRecommendation(BaseModel):
    id: str
    target_resource: str
    category: str  # RIGHTSIZING, SPOT_INSTANCE, IDLE_RESOURCE, STORAGE_TIERING
    current_cost_usd: float
    optimized_cost_usd: float
    monthly_savings_usd: float
    impact: str  # ZERO_DOWNTIME, LOW_RISK, MEDIUM_RISK
    recommendation: str
    auto_remediation_command: str

class CostOptimizer:
    def get_recommendations(self) -> List[OptimizationRecommendation]:
        return [
            OptimizationRecommendation(
                id="OPT-001",
                target_resource="deployment/notification-service",
                category="RIGHTSIZING",
                current_cost_usd=48.00,
                optimized_cost_usd=16.00,
                monthly_savings_usd=32.00,
                impact="ZERO_DOWNTIME",
                recommendation="Reduce requested memory from 1024Mi to 256Mi based on 30-day p99 usage of 118Mi.",
                auto_remediation_command="kubectl set resources deployment/notification-service -n production --requests=memory=256Mi,cpu=100m"
            ),
            OptimizationRecommendation(
                id="OPT-002",
                target_resource="node_group/batch_workers",
                category="SPOT_INSTANCE",
                current_cost_usd=140.00,
                optimized_cost_usd=42.00,
                monthly_savings_usd=98.00,
                impact="LOW_RISK",
                recommendation="Migrate non-critical async worker node group to AWS EC2 Spot Instances (70% discount).",
                auto_remediation_command="terraform apply -var='worker_capacity_type=SPOT'"
            ),
            OptimizationRecommendation(
                id="OPT-003",
                target_resource="ebs_volume/vol-098f12a38b",
                category="IDLE_RESOURCE",
                current_cost_usd=24.00,
                optimized_cost_usd=0.00,
                monthly_savings_usd=24.00,
                impact="ZERO_DOWNTIME",
                recommendation="Delete unattached gp3 EBS volume orphaned after staging test teardown.",
                auto_remediation_command="aws ec2 delete-volume --volume-id vol-098f12a38b"
            )
        ]
