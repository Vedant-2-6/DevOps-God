from rich.console import Console
from rich.panel import Panel
from core.scaffold.generator import ScaffoldGenerator

console = Console()

def run_scaffold(project_name: str, output_dir: str):
    console.print(f"[bold cyan]🚀 Bootstrapping new project:[/bold cyan] {project_name}")
    generator = ScaffoldGenerator()
    result = generator.generate(project_name, output_dir)
    
    if result.success:
        console.print(Panel.fit(
            f"[bold green]Success![/bold green]\n\n"
            f"Created {result.files_created} files in [yellow]{result.target_dir}[/yellow].\n"
            f"Project contains baked-in:\n"
            f"  - Non-root Dockerfile\n"
            f"  - Kubernetes Deployment with Resource Quotas\n"
            f"  - GitHub Actions CI/CD Pipeline\n"
            f"  - Terraform IaC Skeleton",
            title="DevOps-God Scaffold", border_style="green"
        ))
    else:
        console.print(f"[bold red]Error:[/bold red] {result.error}")
