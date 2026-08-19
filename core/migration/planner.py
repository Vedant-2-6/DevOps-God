from pathlib import Path
from pydantic import BaseModel
from typing import List

class MigrationPlan(BaseModel):
    source: str
    target: str
    steps: List[str]
    estimated_downtime_minutes: int
    complexity: str
    runbook_path: str

class MigrationPlanner:
    def plan(self, source: str, target: str, project_name: str, output_dir: Path) -> MigrationPlan:
        steps = []
        complexity = "LOW"
        downtime = 5
        
        # Region to region
        if source.startswith("aws:") and target.startswith("aws:"):
            steps = [
                f"1. Snapshot RDS database in {source}.",
                f"2. Replicate snapshot to {target}.",
                f"3. Run Infracost/Checkov on target terraform workspace.",
                f"4. Terraform apply in {target}.",
                "5. Restore RDS snapshot.",
                "6. Update Route53 weighting for Blue/Green cutover."
            ]
        else:
            # Cross cloud
            complexity = "HIGH"
            downtime = 60
            steps = [
                f"1. Analyze IAM mapping between {source} and {target}.",
                f"2. Export database using logical dump (pg_dump).",
                f"3. Import into {target} managed database.",
                f"4. Translate Kubernetes Ingress to {target} specific LoadBalancer annotations.",
                f"5. Apply converted Terraform modules."
            ]
            
        runbook = f"# Migration Runbook: {source} -> {target}\n\n## Complexity: {complexity}\n\n"
        for step in steps:
            runbook += f"- {step}\n"
            
        out_path = output_dir / f"{project_name}_migration.md"
        out_path.write_text(runbook)
        
        return MigrationPlan(
            source=source,
            target=target,
            steps=steps,
            estimated_downtime_minutes=downtime,
            complexity=complexity,
            runbook_path=str(out_path)
        )
