"""
Cost Estimator: Calculates monthly cloud infrastructure spend across compute, storage, and networking.
"""
from typing import List, Dict
from pydantic import BaseModel

class ResourceCost(BaseModel):
    resource_id: str
    resource_type: str  # EKS_CLUSTER, EC2_NODE_GROUP, RDS_POSTGRES, NAT_GATEWAY, S3_STORAGE
    monthly_cost_usd: float
    hourly_rate_usd: float
    unit: str
    region: str = "us-east-1"

class CostBreakdown(BaseModel):
    currency: str = "USD"
    total_monthly_usd: float
    total_hourly_usd: float
    breakdown_by_category: Dict[str, float]
    resources: List[ResourceCost]

class CostEstimator:
    def estimate_costs(self) -> CostBreakdown:
        resources = [
            ResourceCost(
                resource_id="aws_eks_cluster.production",
                resource_type="EKS_CONTROL_PLANE",
                monthly_cost_usd=73.00,
                hourly_rate_usd=0.10,
                unit="1 cluster",
                region="us-east-1"
            ),
            ResourceCost(
                resource_id="aws_eks_node_group.spot_workers",
                resource_type="EC2_SPOT_INSTANCES (6x m6i.xlarge)",
                monthly_cost_usd=286.40,
                hourly_rate_usd=0.398,
                unit="6 nodes",
                region="us-east-1"
            ),
            ResourceCost(
                resource_id="aws_db_instance.postgres_primary",
                resource_type="RDS_POSTGRES (db.r6g.xlarge Multi-AZ)",
                monthly_cost_usd=348.20,
                hourly_rate_usd=0.484,
                unit="Multi-AZ Primary",
                region="us-east-1"
            ),
            ResourceCost(
                resource_id="aws_nat_gateway.vpc_nat",
                resource_type="NAT_GATEWAY",
                monthly_cost_usd=64.80,
                hourly_rate_usd=0.09,
                unit="2 AZs",
                region="us-east-1"
            ),
            ResourceCost(
                resource_id="aws_lb.ingress_alb",
                resource_type="APPLICATION_LOAD_BALANCER",
                monthly_cost_usd=22.50,
                hourly_rate_usd=0.031,
                unit="1 ALB + LCU",
                region="us-east-1"
            ),
            ResourceCost(
                resource_id="aws_s3_bucket.artifacts",
                resource_type="S3_STANDARD_STORAGE",
                monthly_cost_usd=14.20,
                hourly_rate_usd=0.019,
                unit="600 GB",
                region="us-east-1"
            )
        ]

        total_monthly = sum(r.monthly_cost_usd for r in resources)
        total_hourly = sum(r.hourly_rate_usd for r in resources)

        return CostBreakdown(
            total_monthly_usd=round(total_monthly, 2),
            total_hourly_usd=round(total_hourly, 3),
            breakdown_by_category={
                "Compute (EKS & EC2)": 359.40,
                "Databases (RDS & Redis)": 348.20,
                "Networking (NAT & ALB)": 87.30,
                "Storage & Observability": 14.20
            },
            resources=resources
        )
