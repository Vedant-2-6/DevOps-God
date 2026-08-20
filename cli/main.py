"""
DevOps-God: The Autonomous Cloud-Native Platform Engineering & SRE Control Plane CLI.
"""
import sys
import io

# Ensure UTF-8 encoding on Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import typer
from rich.console import Console

from cli.commands.status import run_status
from cli.commands.audit import run_audit
from cli.commands.heal import run_heal
from cli.commands.chaos import run_chaos
from cli.commands.cost import run_cost
from cli.commands.deploy import run_deploy
from cli.commands.serve import run_serve
from cli.commands.scaffold import run_scaffold
from cli.commands.pipeline import run_pipeline
from cli.commands.modernize import run_modernize
from cli.commands.plan import run_plan
from cli.tui import run_tui

app = typer.Typer(
    name="godops",
    help="⚡ DevOps-God: Autonomous AI SRE & Cloud-Native Platform Engineering Engine",
    add_completion=False
)

@app.command(name="modernize", help="✨ Audit & auto-upgrade Dockerfiles, K8s, CI/CD, and IaC to production standards")
def modernize_cmd(
    path: str = typer.Option(".", "--path", "-p", help="Target project directory"),
    apply: bool = typer.Option(False, "--apply", "-a", help="Automatically apply all recommended upgrades in-place"),
    agent: str = typer.Option("auto", "--agent", help="AI agent engine to use (auto, agy, claude, ollama, llm)")
):
    run_modernize(path, apply=apply, agent=agent)

@app.command(name="status", help="📊 View live cluster topology, golden signals, and host metrics")
def status_cmd():
    run_status()

@app.command(name="init", help="🚀 Bootstrap a local DevOps-God Kubernetes cluster using Kind")
def init_cmd():
    from cli.commands.init import run_init
    run_init()

@app.command(name="audit", help="🛡️  Run DevSecOps security audit, OPA policy evaluation, and SBOM")
def audit_cmd():
    run_audit()

@app.command(name="heal", help="🤖 Trigger Autonomous AI SRE root-cause diagnosis & closed-loop remediation")
def heal_cmd(
    service: str = typer.Option(None, "--service", "-s", help="Target service name to heal")
):
    run_heal(service)

@app.command(name="chaos", help="💥 Inject Chaos Engineering faults to test SLO resilience")
def chaos_cmd(
    target: str = typer.Option("order-service", "--target", "-t", help="Target microservice"),
    fault: str = typer.Option("oom_killed", "--type", "-f", help="Fault type: oom_killed, crashloop, latency_spike, cpu_throttling")
):
    run_chaos(target, fault)

@app.command(name="cost", help="💰 Estimate cloud infrastructure costs and view FinOps rightsizing savings")
def cost_cmd():
    run_cost()

@app.command(name="deploy", help="🚀 Single-command progressive canary deployment via GitOps")
def deploy_cmd(
    service: str = typer.Option("order-service", "--service", "-s", help="Microservice name"),
    version: str = typer.Option("v2.4.2", "--version", "-v", help="Container image tag / version"),
    strategy: str = typer.Option("CANARY", "--strategy", help="Deployment strategy (CANARY, BLUE_GREEN, ROLLING)")
):
    run_deploy(service, version, strategy)

@app.command(name="local-deploy", help="🐳 Build & run a scaffolded project on the local Docker daemon")
def local_deploy_cmd(
    project_dir: str = typer.Argument(..., help="Path to the project directory containing a Dockerfile"),
    image: str = typer.Option("devops-god-app", "--image", "-i", help="Docker image name to build"),
    port: int = typer.Option(0, "--port", "-p", help="Host port (0 = auto-assign)"),
):
    run_local_deploy(project_dir, image, port)

@app.command(name="ps", help="📦 List all running DevOps-God containers")
def ps_cmd():
    from core.infrastructure.docker_runner import DockerRunner
    from rich.table import Table
    runner = DockerRunner()
    rows = runner.list_running()
    if not rows:
        Console().print("[yellow]No running containers.[/yellow]")
        return
    t = Table(title="Running Containers", border_style="blue")
    t.add_column("Name", style="cyan"); t.add_column("Status"); t.add_column("Ports")
    for r in rows:
        t.add_row(r["name"], r["status"], r["ports"])
    Console().print(t)

@app.command(name="stop", help="🛑 Stop and remove a running container")
def stop_cmd(
    name: str = typer.Argument(..., help="Container / image name to stop")
):
    from core.infrastructure.docker_runner import DockerRunner
    ok = DockerRunner().stop(name)
    Console().print(f"{'[green]✅ Stopped' if ok else '[red]❌ Failed to stop'} {name}[/]")

@app.command(name="scaffold", help="🏗️  Generate a new Day-1 ready project or bootstrap DevOps into an existing repo")
def scaffold_cmd(
    name: str = typer.Argument(".", help="Project name (or '.' for current directory)"),
    out: str = typer.Option(".", "--out", "-o", help="Output directory"),
    existing: bool = typer.Option(False, "--existing", "-e", help="Scaffold into an existing project without overwriting Dockerfile/code"),
    profile: str = typer.Option("enterprise", "--profile", "-p", help="Scaffolding profile: 'enterprise' (Modular Azure/AWS Terraform + Azure DevOps/GitHub CI/CD) or 'k8s' (Kubernetes + Helm)")
):
    run_scaffold(name, out, allow_existing=existing, profile=profile)

@app.command(name="plan", help="🏛️  Compare 3 cloud architecture tiers (Enterprise HA, Growth Mid-Scale, Budget) with pricing and generate godops-docs/")
def plan_cmd(
    cloud: str = typer.Option("aws", "--cloud", "-c", help="Cloud provider: aws, azure, gcp, oci, k8s"),
    path: str = typer.Option(".", "--path", "-p", help="Target project directory"),
    tier: str = typer.Option(None, "--tier", "-t", help="Tier to materialize: enterprise, growth, budget"),
    apply: bool = typer.Option(False, "--apply", "-a", help="Materialize architecture assets and generate godops-docs/ report immediately")
):
    run_plan(cloud=cloud, project_dir=path, tier=tier, apply=apply)

@app.command(name="apply", help="🚦 Run a guided implementation pipeline for a proposed infrastructure change")
def apply_cmd(
    service: str = typer.Argument(..., help="Target service name"),
    change: str = typer.Argument(..., help="Description of the change")
):
    run_pipeline(service, change)

@app.command(name="migrate", help="🔄 Generate a migration runbook between cloud environments")
def migrate_cmd(
    source: str = typer.Argument(..., help="Source environment (e.g., aws:us-east-1)"),
    target: str = typer.Argument(..., help="Target environment (e.g., azure:eastus)"),
    project: str = typer.Argument(..., help="Project name"),
    out: str = typer.Option(".", "--out", "-o", help="Output directory")
):
    from core.migration.planner import MigrationPlanner
    from pathlib import Path
    import os
    
    planner = MigrationPlanner()
    out_dir = Path(out)
    if not out_dir.exists():
        os.makedirs(out_dir)
        
    plan = planner.plan(source, target, project, out_dir)
    typer.echo(f"✅ Migration plan generated at: {plan.runbook_path}")
    typer.echo(f"Complexity: {plan.complexity}, Estimated Downtime: {plan.estimated_downtime_minutes}m")

@app.command(name="tui", help="🖥️  Launch real-time interactive terminal dashboard")
def tui_cmd():
    run_tui()

@app.command(name="serve", help="🌐 Launch the Web Control Plane Dashboard & REST/WebSocket API")
def serve_cmd(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host address to bind"),
    port: int = typer.Option(8000, "--port", "-p", help="Port number to bind")
):
    run_serve(host, port)

@app.command(name="webhook-serve", help="💬 Start ChatOps webhook server (Prometheus + Slack integration)")
def webhook_serve_cmd(
    host: str = typer.Option("0.0.0.0", "--host", "-h", help="Host to bind"),
    port: int = typer.Option(9000, "--port", "-p", help="Port to bind"),
):
    import uvicorn
    from core.server.webhook_receiver import app as webhook_app
    Console().print(
        f"[bold green]🚀 ChatOps Webhook Server starting on http://{host}:{port}[/bold green]\n"
        f"  POST /webhooks/prometheus — AlertManager\n"
        f"  POST /webhooks/slack      — Slack slash commands\n"
        f"  GET  /status              — Pending approvals\n"
        f"  Docs: http://{host}:{port}/docs"
    )
    uvicorn.run(webhook_app, host=host, port=port, log_level="info")

if __name__ == "__main__":
    app()
