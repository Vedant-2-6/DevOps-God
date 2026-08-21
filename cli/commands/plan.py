"""
CLI Command: godops plan
Interactive Cloud-Agnostic Architecture Decision Engine & Multi-Tier FinOps Wizard.
Performs Deep AST & Dependency Inspection across your codebase, allows interactive
cloud and tier selection, personalization of environments, and materializes infrastructure.
"""
from pathlib import Path
import sys
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

from core.architecture.planner import ArchitecturePlanner
from core.architecture.generator import ArchitectureGenerator

console = Console()


def run_plan(
    cloud: str = "aws",
    project_dir: str = ".",
    tier: str = None,
    apply: bool = False,
    interactive: bool = True
):
    target = Path(project_dir).resolve()
    project_name = target.name if target.name not in ("", ".") else "app"

    console.print(f"[bold cyan]🏛️ DevOps-God Universal Architecture & Cloud Cost Planner[/bold cyan]")
    console.print(f"[dim]Performing Deep AST & Dependency Inspection on [yellow]{target}[/yellow]...[/dim]\n")

    planner = ArchitecturePlanner()
    
    # Non-interactive mode when --apply and --tier are explicitly passed
    is_automated = apply and (tier is not None)

    # 1. Step 1: Deep Codebase Inspection
    initial_plan = planner.plan(project_name=project_name, cloud_provider=cloud, root_dir=str(target))
    fp = initial_plan.fingerprint

    if fp:
        db_str = ", ".join(fp.databases).upper() if fp.databases else "None detected"
        driver_str = ", ".join(fp.db_drivers) if fp.db_drivers else "Standard"
        ws_str = "[bold green]✅ Detected[/bold green] (Socket.io/WS ➔ Redis / PubSub required)" if fp.has_websockets else "[dim]None[/dim]"
        upload_str = "[bold green]✅ Detected[/bold green] (Multer/Uploads ➔ S3 / Blob Storage required)" if fp.has_file_uploads else "[dim]None[/dim]"
        heavy_str = "[bold yellow]⚠️ OCR / ML Compute[/bold yellow] (Allocating 1.5GB - 2GB RAM buffer)" if fp.is_heavy_compute else f"Standard Web Profile ({fp.recommended_vcpu} vCPU, {fp.recommended_memory_mb}MB RAM)"

        console.print(Panel(
            f"  • [bold]Project Target:[/bold] [cyan]{fp.project_name}[/cyan] ({fp.primary_language})\n"
            f"  • [bold]Detected Data Layer:[/bold] [yellow]{db_str}[/yellow] [dim]({driver_str})[/dim]\n"
            f"  • [bold]Real-Time & WebSockets:[/bold] {ws_str}\n"
            f"  • [bold]Media & File Storage:[/bold] {upload_str}\n"
            f"  • [bold]Compute Sizing Profile:[/bold] {heavy_str}",
            title="🔍 Deep AST & Dependency Inspection Findings",
            border_style="magenta"
        ))
        console.print()

    # Interactive Cloud Selection (if running interactively and not specified via CLI flag)
    selected_cloud = cloud.lower()
    if interactive and not is_automated and sys.stdin.isatty():
        chosen_cloud_input = Prompt.ask(
            "[bold cyan]Select Target Cloud Provider[/bold cyan]",
            choices=["aws", "azure", "gcp", "oci", "k8s"],
            default=selected_cloud
        )
        selected_cloud = chosen_cloud_input.lower()

    # Generate plan for the chosen cloud
    plan = planner.plan(project_name=project_name, cloud_provider=selected_cloud, root_dir=str(target), fingerprint=fp)

    # 2. Step 2: Display 3 Architectural Tiers Table
    table = Table(title=f"Architectural Options for {selected_cloud.upper()} ({project_name})", border_style="cyan", header_style="bold magenta")
    table.add_column("Key", style="dim", width=4)
    table.add_column("Tier", style="bold cyan", width=14)
    table.add_column("Monthly Spend ($)", style="bold green", width=18)
    table.add_column("Concurrency / Capacity", style="yellow", width=25)
    table.add_column("SLA", style="bold white", width=10)
    table.add_column("Tailored Cloud Services", style="white", width=42)

    tier_map = {"1": "enterprise", "2": "growth", "3": "budget"}
    for idx, tier_key in [("1", "enterprise"), ("2", "growth"), ("3", "budget")]:
        opt = plan.options.get(tier_key)
        if opt:
            services_short = ", ".join(s.service_name.split()[0] + " " + s.service_name.split()[1] if len(s.service_name.split()) > 1 else s.service_name for s in opt.services[:4])
            rec_tag = " [bold green](RECOMMENDED)[/bold green]" if tier_key == plan.recommended_tier else ""
            table.add_row(
                idx,
                f"{tier_key.upper()}{rec_tag}",
                f"${opt.estimated_monthly_cost_min:.0f} - ${opt.estimated_monthly_cost_max:.0f} /mo",
                opt.max_concurrent_users,
                opt.sla,
                services_short
            )

    console.print(table)
    console.print()

    # 3. Step 3: Print Detailed Breakdown of Each Option
    for tier_key in ["enterprise", "growth", "budget"]:
        opt = plan.options.get(tier_key)
        if opt:
            s_list = "\n".join(f"  • [bold]{s.service_name}[/bold] ({s.tier_spec}) ➔ [green]${s.monthly_cost_usd:.2f}/mo[/green]" for s in opt.services)
            console.print(Panel(
                f"[bold]{opt.title}[/bold]\n"
                f"[dim]{opt.badge}[/dim]\n\n"
                f"[yellow]Summary:[/yellow] {opt.summary}\n\n"
                f"[yellow]Bill of Materials (Tailored to Codebase AST):[/yellow]\n{s_list}\n\n"
                f"[yellow]Best For:[/yellow] {opt.best_for}",
                title=f"Tier: {tier_key.upper()}",
                border_style="green" if tier_key == "growth" else "blue"
            ))

    # 4. Step 4: Interactive Selection or Automated Dispatch
    selected_tier = None
    if tier:
        selected_tier = tier_map.get(tier.lower(), tier.lower())

    if not selected_tier:
        if interactive and sys.stdin.isatty():
            choice = Prompt.ask(
                "\n[bold yellow]Select Architecture Tier to materialize[/bold yellow] ([bold green]1[/bold green]: Enterprise HA, [bold green]2[/bold green]: Growth Mid-Scale, [bold green]3[/bold green]: Budget, [bold red]q[/bold red]: Quit)",
                choices=["1", "2", "3", "enterprise", "growth", "budget", "q", "quit"],
                default="2"
            )
            if choice.lower() in ("q", "quit"):
                console.print("[dim]Exiting architecture planner without modifying files.[/dim]")
                return
            selected_tier = tier_map.get(choice.lower(), choice.lower())
        else:
            console.print("[bold yellow]To generate the personalized infrastructure, modular Terraform, CNCF manifests, and godops-docs/ report:[/bold yellow]")
            console.print(f"Run: [bold green]godops plan --cloud {selected_cloud} --tier growth --apply[/bold green]\n")
            return

    if selected_tier not in plan.options:
        console.print(f"[red]Invalid tier: {selected_tier}. Choose from: enterprise, growth, budget[/red]")
        return

    chosen_option = plan.options[selected_tier]

    # Confirmation Prompt if in interactive mode and apply wasn't explicitly forced
    if interactive and not apply and sys.stdin.isatty():
        should_apply = Confirm.ask(f"\n[bold cyan]Generate full Modular Terraform ({selected_cloud.upper()}), CNCF K8s, Grafana dashboards, and godops-docs/ report now?[/bold cyan]", default=True)
        if not should_apply:
            console.print("[dim]Operation cancelled. No files were written.[/dim]")
            return

    # 5. Step 5: Materialization
    console.print(f"\n[bold green]🚀 Materializing {chosen_option.title}...[/bold green]")
    generator = ArchitectureGenerator()
    report = generator.generate(str(target), chosen_option, project_name=project_name)

    console.print(Panel.fit(
        f"[bold green]Architecture Successfully Generated & Documented![/bold green]\n\n"
        f"  📁 [bold]godops-docs Report:[/bold] [yellow]{report.report_file_path}[/yellow]\n"
        f"  📁 [bold]CNCF Kubernetes Manifests:[/bold] k8s/ (Deployment, PDB, NetworkPolicy, HPA v2)\n"
        f"  📁 [bold]Observability & Golden Signals:[/bold] observability/ (Grafana RED/USE + Alerts)\n"
        f"  📁 [bold]Modular Terraform IaC:[/bold] terraform/modules/ & terraform/env/ (dev, prod)\n\n"
        f"  💰 [bold]Target Monthly Spend:[/bold] [green]${chosen_option.estimated_monthly_cost_min:.2f} - ${chosen_option.estimated_monthly_cost_max:.2f} USD[/green]\n"
        f"  🛡️ [bold]SLA Guarantee:[/bold] [cyan]{chosen_option.sla}[/cyan]",
        title="DevOps-God Architecture Decision Engine",
        border_style="green"
    ))
