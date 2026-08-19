"""
Command: cost - FinOps predictive cloud cost estimator and rightsizing optimizer.
"""
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from core.finops.estimator import CostEstimator
from core.finops.optimizer import CostOptimizer

def run_cost():
    console = Console(legacy_windows=False)
    estimator = CostEstimator()
    optimizer = CostOptimizer()

    console.print("\n[bold cyan][FinOps] CLOUD COST ESTIMATION & RIGHTSIZING ENGINE[/bold cyan]\n")

    breakdown = estimator.estimate_costs()
    recs = optimizer.get_recommendations()

    # Cost Breakdown Table
    table = Table(title="Estimated Cloud Infrastructure Spend (AWS us-east-1)", header_style="bold green", border_style="dim")
    table.add_column("Resource", style="bold cyan")
    table.add_column("Type")
    table.add_column("Unit", style="dim")
    table.add_column("Hourly ($)", justify="right")
    table.add_column("Monthly ($)", justify="right", style="bold white")

    for r in breakdown.resources:
        table.add_row(
            r.resource_id,
            r.resource_type,
            r.unit,
            f"${r.hourly_rate_usd:.3f}",
            f"${r.monthly_cost_usd:.2f}"
        )

    console.print(table)

    # Category Summary
    total_text = Text()
    total_text.append(f"Total Estimated Monthly Spend: ${breakdown.total_monthly_usd:.2f} USD\n", style="bold green")
    for cat, val in breakdown.breakdown_by_category.items():
        total_text.append(f"  * {cat}: ${val:.2f}\n", style="dim")
    console.print(Panel(total_text, title="Monthly Budget Summary", border_style="cyan"))

    # Optimization Recommendations
    rec_table = Table(title="Rightsizing & FinOps Cost Optimization Opportunities", header_style="bold yellow", border_style="dim")
    rec_table.add_column("ID", style="bold cyan")
    rec_table.add_column("Target", style="bold white")
    rec_table.add_column("Category")
    rec_table.add_column("Monthly Savings ($)", justify="right", style="bold green")
    rec_table.add_column("Impact", style="dim")
    rec_table.add_column("Action")

    total_savings = 0.0
    for rec in recs:
        total_savings += rec.monthly_savings_usd
        rec_table.add_row(
            rec.id,
            rec.target_resource,
            rec.category,
            f"${rec.monthly_savings_usd:.2f}",
            rec.impact,
            rec.recommendation
        )

    console.print(rec_table)
    console.print(f"\n[bold green]Total Identified Savings: ${total_savings:.2f}/month (${total_savings * 12:.2f}/year)[/bold green]\n")
