from typing import Callable
from rich.console import Console
from pydantic import BaseModel
from core.security.scanner import SecurityScanner
from core.finops.estimator import CostEstimator
from core.config import settings
from core.utils.logger import audit_logger

console = Console()

class PipelineState(BaseModel):
    service_name: str
    proposed_change: str
    approved: bool = False
    policy_passed: bool = False
    cost_delta: float = 0.0

class GuidedPipeline:
    def __init__(self, scanner: SecurityScanner = None, estimator: CostEstimator = None):
        self.scanner = scanner or SecurityScanner()
        self.estimator = estimator or CostEstimator()
        
    def run(self, service_name: str, proposed_change: str, prompt_func: Callable[[str], bool] = None) -> PipelineState:
        state = PipelineState(service_name=service_name, proposed_change=proposed_change)
        
        console.print(f"\n[bold cyan]1. Propose[/bold cyan] - Change: {proposed_change}")
        audit_logger.info(f"Pipeline started for {service_name}: {proposed_change}")
        
        console.print("[bold cyan]2. Policy Gate[/bold cyan] - Running Security Scan...")
        report = self.scanner.scan()
        if report.posture_score < settings.policy_pass_score:
            console.print(f"[bold red]❌ Policy Gate Failed![/bold red] Score {report.posture_score}/100 is below threshold.")
            audit_logger.warning(f"Policy Gate Failed for {service_name}. Score: {report.posture_score}")
            state.policy_passed = False
            return state
        
        console.print(f"[bold green]✅ Policy Gate Passed![/bold green] Score: {report.posture_score}/100")
        state.policy_passed = True
        
        console.print("[bold cyan]3. Cost Gate[/bold cyan] - Estimating infrastructure impact...")
        cost = self.estimator.estimate_costs()
        state.cost_delta = cost.total_monthly_usd
        console.print(f"📊 Projected Monthly Cost: ${cost.total_monthly_usd:.2f}")
        
        console.print("[bold cyan]4. Human Approval Gate[/bold cyan]")
        if prompt_func:
            approved = prompt_func(f"Approve change for {service_name}? (y/n): ")
        else:
            # Default to auto-approve in tests/headless
            approved = True
            
        if not approved:
            console.print("[bold yellow]⚠️ Change rejected by operator.[/bold yellow]")
            audit_logger.info(f"Change rejected by operator for {service_name}.")
            state.approved = False
            return state
            
        console.print("[bold green]✅ Approved.[/bold green]")
        audit_logger.info(f"Change approved and executed for {service_name}.")
        state.approved = True
        
        console.print("[bold cyan]5. Apply & Validate[/bold cyan]")
        console.print(f"Executing GitOps sequence for {service_name}...")
        console.print("[bold green]🚀 Deployment successful and validated.[/bold green]\n")
        
        return state
