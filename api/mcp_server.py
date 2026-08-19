import asyncio
from mcp.server.fastmcp import FastMCP
from core.security.scanner import SecurityScanner
from core.finops.estimator import CostEstimator
from core.healing.detector import Incident
from core.healing.diagnostician import AIDiagnostician
from core.healing.remediator import RemediationEngine
from core.scaffold.generator import ScaffoldGenerator

mcp = FastMCP("DevOps-God")

@mcp.tool()
def scan_security() -> str:
    """Run a DevSecOps security audit across the repository."""
    scanner = SecurityScanner()
    report = scanner.scan()
    return f"Security Posture Score: {report.posture_score}/100. Findings: {sum(report.findings_count.values())}"

@mcp.tool()
def estimate_cost() -> str:
    """Estimate monthly cloud infrastructure costs."""
    estimator = CostEstimator()
    breakdown = estimator.estimate_costs()
    return f"Estimated Total Monthly Cost: ${breakdown.total_monthly_usd:.2f} USD"

@mcp.tool()
def diagnose_and_remediate(service_name: str, incident_type: str = "OOMKilled") -> str:
    """Diagnose an incident and generate a remediation plan."""
    incident = Incident(
        id="INC-MCP-123",
        service=service_name,
        severity="HIGH",
        incident_type=incident_type,
        status="OPEN",
        title=f"{incident_type} in {service_name}",
        description="Triggered via MCP",
        metrics_snapshot={}
    )
    diagnostician = AIDiagnostician()
    report = diagnostician.diagnose(incident)
    
    engine = RemediationEngine()
    plan = engine.plan_and_execute(incident, report)
    
    return f"Remediation Plan Generated. Strategy: {plan.strategy}. Pr URL: {plan.gitops_pr_url}"

@mcp.tool()
def scaffold_project(project_name: str, output_dir: str = ".") -> str:
    """Scaffold a new Day-1 ready microservice project."""
    generator = ScaffoldGenerator()
    result = generator.generate(project_name, output_dir)
    if result.success:
        return f"Successfully created {result.files_created} files in {result.target_dir}"
    return f"Failed to scaffold: {result.error}"

if __name__ == "__main__":
    mcp.run(transport='stdio')
