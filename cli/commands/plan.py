"""
CLI Command: godops plan
Interactive Cloud-Agnostic Architecture Decision Engine & Multi-Tier Cost Planner.
Presents 3 distinct architectural options (Enterprise HA, Growth Mid-Scale, Budget 3-Tier)
with exact monthly costs, service bills of materials, and generates godops-docs/ report.
"""
from pathlib import Path
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt

from core.architecture.planner import ArchitecturePlanner
from core.architecture.generator import ArchitectureGenerator

console = Console()


def run_plan(
    cloud: str = "aws",
    project_dir: str = ".",
    tier: str = None,
    apply: bool = False
):
    target = Path(project_dir).resolve()
    project_name = target.name if target.name not in ("", ".") else "app"

    console.print(f"[bold cyan]🏛️ DevOps-God Universal Architecture & Cloud Cost Planner[/bold cyan]")
    console.print(f"[dim]Analyzing project: [yellow]{project_name}[/yellow] for Cloud: [green]{cloud.upper()}[/green][/dim]\n")

    planner = ArchitecturePlanner()
    plan = planner.plan(project_name=project_name, cloud_provider=cloud)

    # 1. Display 3 Architectural Tiers
    table = Table(title=f"Architectural Options for {cloud.upper()} ({project_name})", border_style="cyan", header_style="bold magenta")
    table.add_column("Tier", style="bold cyan", width=12)
    table.add_column("Monthly Spend ($)", style="bold green", width=18)
    table.add_column("Concurrency / Capacity", style="yellow", width=25)
    table.add_column("SLA", style="bold white", width=10)
    table.add_column("Core Cloud Services", style="white", width=45)

    for tier_key in ["enterprise", "growth", "budget"]:
        opt = plan.options.get(tier_key)
        if opt:
            services_short = ", ".join(s.service_name.split()[0] + " " + s.service_name.split()[1] if len(s.service_name.split()) > 1 else s.service_name for s in opt.services[:4])
            rec_tag = " [bold green](RECOMMENDED)[/bold green]" if tier_key == plan.recommended_tier else ""
            table.add_row(
                f"{tier_key.upper()}{rec_tag}",
                f"${opt.estimated_monthly_cost_min:.0f} - ${opt.estimated_monthly_cost_max:.0f} /mo",
                opt.max_concurrent_users,
                opt.sla,
                services_short
            )

    console.print(table)
    console.print()

    # 2. Print Detailed Breakdown of Each Option
    for tier_key in ["enterprise", "growth", "budget"]:
        opt = plan.options.get(tier_key)
        if opt:
            s_list = "\n".join(f"  • [bold]{s.service_name}[/bold] ({s.tier_spec}) ➔ [green]${s.monthly_cost_usd:.2f}/mo[/green]" for s in opt.services)
            console.print(Panel(
                f"[bold]{opt.title}[/bold]\n"
                f"[dim]{opt.badge}[/dim]\n\n"
                f"[yellow]Summary:[/yellow] {opt.summary}\n\n"
                f"[yellow]Bill of Materials:[/yellow]\n{s_list}\n\n"
                f"[yellow]Best For:[/yellow] {opt.best_for}",
                title=f"Tier: {tier_key.upper()}",
                border_style="green" if tier_key == "growth" else "blue"
            ))

    # 3. Interactive Selection or Command-line flag
    selected_tier = tier.lower() if tier else None
    if not selected_tier and not apply:
        console.print("[bold yellow]To generate the full infrastructure, modular Terraform, CNCF manifests, and godops-docs/ report:[/bold yellow]")
        console.print(f"Run: [bold green]godops plan --cloud {cloud} --tier growth --apply[/bold green]\n")
        return

    if not selected_tier:
        selected_tier = plan.recommended_tier

    if selected_tier not in plan.options:
        console.print(f"[red]Invalid tier: {selected_tier}. Choose from: enterprise, growth, budget[/red]")
        return

    chosen_option = plan.options[selected_tier]
    console.print(f"\n[bold green]🚀 Materializing {chosen_option.title}...[/bold green]")

    generator = ArchitectureGenerator()
    report = generator.generate(str(target), chosen_option, project_name=project_name)

    console.print(Panel.fit(
        f"[bold green]Architecture Successfully Generated & Documented![/bold green]\n\n"
        f"  📁 [bold]godops-docs Report:[/bold] [yellow]{report.report_file_path}[/yellow]\n"
        f"  📁 [bold]CNCF Kubernetes Manifests:[/bold] k8s/ (Deployment, PDB, NetworkPolicy, HPA v2)\n"
        f"  📁 [bold]Observability & Golden Signals:[/bold] observability/ (Grafana RED/USE + Alerts)\n"
        f"  📁 [bold]Modular Terraform IaC:[/bold] terraform/env/ & terraform/modules/\n\n"
        f"  💰 [bold]Target Monthly Spend:[/bold] [green]${chosen_option.estimated_monthly_cost_min:.2f} - ${chosen_option.estimated_monthly_cost_max:.2f} USD[/green]\n"
        f"  🛡️ [bold]SLA Guarantee:[/bold] [cyan]{chosen_option.sla}[/cyan]",
        title="DevOps-God Architecture Engine",
        border_style="green"
    ))
