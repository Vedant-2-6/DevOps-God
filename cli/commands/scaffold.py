from rich.console import Console
from rich.panel import Panel
from core.scaffold.generator import ScaffoldGenerator

console = Console()

def run_scaffold(project_name: str, output_dir: str, allow_existing: bool = False, profile: str = "enterprise"):
    console.print(f"[bold cyan]🚀 Bootstrapping DevOps infrastructure:[/bold cyan] {project_name} [dim](Profile: {profile})[/dim]")
    generator = ScaffoldGenerator()
    result = generator.generate(project_name, output_dir, allow_existing=allow_existing, profile=profile)
    
    if result.success:
        preserved_msg = "\n[bold cyan]ℹ️  Preserved your existing Dockerfile & source files![/bold cyan]" if result.preserved_existing else ""
        
        if profile in ("enterprise", "azure", "modular"):
            details = (
                "  ✅ Modular Terraform IaC (terraform/modules/ & env/dev, env/uat, env/prod)\n"
                "  ✅ Azure DevOps Terraform Pipeline with tfsec (azure-pipelines-terraform.yml)\n"
                "  ✅ Azure DevOps Backend CD with ACR & Health Polling (azure-pipelines-backend.yml)\n"
                "  ✅ Azure Static Web Apps Frontend CI/CD (.github/workflows/deploy-azure-swa.yml)\n"
                "  ✅ Kubernetes Microservice Topology & Ingress (k8s/)\n"
                "  ✅ Helm Charts (helm/) & OpenTelemetry Observability (observability/)"
            )
        else:
            details = (
                "  ✅ Kubernetes Deployment & Quotas (k8s/)\n"
                "  ✅ OpenTelemetry & Grafana Dashboards (observability/)\n"
                "  ✅ GitHub Actions CI/CD Security Pipeline (.github/)\n"
                "  ✅ Terraform IaC Skeleton (terraform/)"
            )

        console.print(Panel.fit(
            f"[bold green]Success![/bold green]\n\n"
            f"Generated/verified {result.files_created} DevOps assets in [yellow]{result.target_dir}[/yellow].{preserved_msg}\n\n"
            f"DevOps-God Enterprise Suite Provisioned:\n{details}",
            title="DevOps-God Enterprise Scaffold", border_style="green"
        ))
    else:
        console.print(f"[bold red]Error:[/bold red] {result.error}\n[dim]Tip: Use --allow-existing to scaffold into an existing project directory.[/dim]")
