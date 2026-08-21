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

    # 2. Invoke the Finite State Machine Wizard (RAG-Assistant inspired)
    from core.architecture.wizard.orchestrator import WizardOrchestrator
    
    orchestrator = WizardOrchestrator(fp, selected_cloud)
    if interactive and not is_automated and sys.stdin.isatty():
        tuning_state = orchestrator.run()
        # Create a single dynamic "tier" based on tuning state
        chosen_option = plan.options[plan.recommended_tier]
        chosen_option.title = "Hyper-Personalized Expert Infrastructure"
        chosen_option.badge = "Tailored via Wizard"
        plan.tuning_state = tuning_state
    else:
        # Non-interactive / CI/CD mode
        tier_map = {"1": "enterprise", "2": "growth", "3": "budget"}
        selected_tier = tier_map.get(tier.lower(), tier.lower()) if tier else plan.recommended_tier
        if selected_tier not in plan.options:
            console.print(f"[red]Invalid tier: {selected_tier}. Choose from: enterprise, growth, budget[/red]")
            return
        chosen_option = plan.options[selected_tier]
        plan.tuning_state = None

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
