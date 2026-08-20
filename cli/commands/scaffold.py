from rich.console import Console
from rich.panel import Panel
from core.scaffold.generator import ScaffoldGenerator

console = Console()

def run_scaffold(project_name: str, output_dir: str, allow_existing: bool = False):
    console.print(f"[bold cyan]🚀 Bootstrapping DevOps infrastructure:[/bold cyan] {project_name}")
    generator = ScaffoldGenerator()
    result = generator.generate(project_name, output_dir, allow_existing=allow_existing)
    
    if result.success:
        preserved_msg = "\n[bold cyan]ℹ️  Preserved your existing Dockerfile & source files![/bold cyan]" if result.preserved_existing else ""
        console.print(Panel.fit(
            f"[bold green]Success![/bold green]\n\n"
            f"Generated/verified {result.files_created} DevOps assets in [yellow]{result.target_dir}[/yellow].{preserved_msg}\n\n"
            f"DevOps-God Provisioned:\n"
            f"  ✅ Kubernetes Deployment & Quotas (k8s/)\n"
            f"  ✅ OpenTelemetry & Grafana Dashboards (observability/)\n"
            f"  ✅ GitHub Actions CI/CD Security Pipeline (.github/)\n"
            f"  ✅ Terraform IaC Skeleton (terraform/)",
            title="DevOps-God Scaffold", border_style="green"
        ))
    else:
        console.print(f"[bold red]Error:[/bold red] {result.error}\n[dim]Tip: Use --allow-existing to scaffold into an existing project directory.[/dim]")
