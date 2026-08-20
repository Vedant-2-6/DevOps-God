"""
Command: deploy — real Docker-backed local container deploy via DockerRunner,
plus the original simulated GitOps canary demo (kept for CI/CD demo mode).
"""
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.table import Table
from pathlib import Path
import time
import typer

console = Console(legacy_windows=False)


def run_deploy(service: str = "order-service", version: str = "v2.4.2", strategy: str = "CANARY"):
    """Original simulated GitOps canary demo (kept for showcasing)."""
    console.print(f"\n[bold cyan][GitOps] INITIATING DEPLOYMENT:[/bold cyan] {service}:{version} (Strategy: {strategy})\n")

    steps = [
        ("Building multi-stage container & generating CycloneDX SBOM", 1.2),
        ("Running Trivy vulnerability scan & Cosign signature", 0.9),
        ("Evaluating OPA Rego security & resource policies", 0.6),
        ("Pushing to Container Registry (digest sha256:4f8e...)", 1.0),
        ("Updating GitOps manifest & syncing ArgoCD Application", 0.8),
        ("Flagger Canary rollout (Traffic weight: 10% -> 50% -> 100%)", 2.2),
        ("Validating Prometheus SLO error budget & latency", 0.7)
    ]

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TimeElapsedColumn(),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Deploying...", total=len(steps))

        for desc, duration in steps:
            progress.update(task, description=f"[cyan]{desc}...")
            time.sleep(duration * 0.25)
            progress.advance(task)

    console.print(Panel(
        f"[bold green][SUCCESS] DEPLOYMENT COMPLETED![/bold green]\n"
        f"Service: [bold white]{service}[/bold white]\n"
        f"Version: [bold cyan]{version}[/bold cyan]\n"
        f"Status: [green]100% Healthy (Canary promoted to Primary)[/green]\n"
        f"SLO Impact: [green]0% Error Rate Spike | Zero Downtime[/green]\n"
        f"GitOps Commit: [dim]main@b7c91a0[/dim]",
        title="GitOps Rollout Report",
        border_style="green"
    ))


def run_local_deploy(project_dir: str, image_name: str, port: int = 0):
    """Real Docker deploy: builds the Dockerfile in project_dir and runs a container."""
    from core.infrastructure.docker_runner import DockerRunner

    project_path = Path(project_dir)
    if not project_path.exists():
        console.print(f"[bold red]❌ Project directory not found:[/bold red] {project_dir}")
        raise typer.Exit(1)

    console.print(Panel(
        f"[bold cyan]DevOps-God Local Deploy[/bold cyan]\n"
        f"Project  : [yellow]{project_path.resolve()}[/yellow]\n"
        f"Image    : [yellow]{image_name}[/yellow]\n"
        f"Port     : [yellow]{port if port else 'auto'}[/yellow]",
        title="🐳 Docker Deploy",
        border_style="cyan",
    ))

    try:
        runner = DockerRunner()
    except EnvironmentError as e:
        console.print(f"[bold red]❌ {e}[/bold red]")
        raise typer.Exit(1)

    with console.status("[cyan]Building Docker image…[/cyan]", spinner="dots"):
        info = runner.build_and_run(project_path, image_name, host_port=port)

    if info.status == "error":
        console.print(Panel(
            f"[red]{info.error}[/red]",
            title="❌ Deploy Failed",
            border_style="red",
        ))
        raise typer.Exit(1)

    t = Table(title="🚀 Deployment Successful", border_style="green", show_header=True)
    t.add_column("Field", style="bold")
    t.add_column("Value")
    t.add_row("Image", info.image_name)
    t.add_row("Container ID", info.container_id)
    t.add_row("URL", f"[link]{info.url}[/link]  ← open in browser")
    t.add_row("Status", f"[green]{info.status}[/green]")
    t.add_row("Build Time", f"{info.build_duration_s}s")
    console.print(t)

    running = runner.list_running()
    if running:
        rt = Table(title="📦 Running Containers", border_style="blue")
        rt.add_column("Name", style="cyan")
        rt.add_column("Status")
        rt.add_column("Ports")
        for r in running:
            rt.add_row(r["name"], r["status"], r["ports"])
        console.print(rt)
