import typer
from rich.console import Console
import subprocess
import os
import shutil

def run_init():
    console = Console()
    console.print("[bold cyan]🚀 Initializing DevOps-God Local K8s Cluster via Kind...[/bold cyan]")
    
    # Locate kind executable
    kind_path = shutil.which("kind")
    if not kind_path:
        # Check if it's in the current directory
        if os.path.exists("kind.exe"):
            kind_path = os.path.abspath("kind.exe")
        elif os.path.exists("./kind"):
            kind_path = os.path.abspath("./kind")
        else:
            console.print("[bold red]❌ Error: 'kind' executable not found in PATH or project root.[/bold red]")
            raise typer.Exit(1)
            
    # Check if cluster already exists
    try:
        result = subprocess.run([kind_path, "get", "clusters"], capture_output=True, text=True, check=True)
        if "devops-god" in result.stdout:
            console.print("[bold yellow]⚠️  Cluster 'devops-god' already exists. Skipping creation.[/bold yellow]")
            _set_kubeconfig()
            return
    except subprocess.CalledProcessError as e:
        console.print(f"[bold red]❌ Error checking clusters: {e.stderr}[/bold red]")
        raise typer.Exit(1)

    # Create the cluster
    console.print(f"🐳 Using kind executable at: {kind_path}")
    console.print("📦 Bootstrapping 'devops-god' Kubernetes cluster (this may take a minute)...")
    
    try:
        subprocess.run(
            [kind_path, "create", "cluster", "--name", "devops-god"],
            check=True
        )
        console.print("[bold green]✅ Local Kubernetes cluster 'devops-god' successfully created![/bold green]")
        _set_kubeconfig()
    except subprocess.CalledProcessError:
        console.print("[bold red]❌ Failed to create cluster. Make sure Docker Desktop is running.[/bold red]")
        raise typer.Exit(1)

def _set_kubeconfig():
    console = Console()
    console.print("[dim]Updating local kubeconfig context to 'kind-devops-god'...[/dim]")
    try:
        subprocess.run(["kubectl", "cluster-info", "--context", "kind-devops-god"], check=True, capture_output=True)
        console.print("[bold green]✅ Connected to 'devops-god' cluster.[/bold green]")
    except Exception:
        console.print("[bold yellow]⚠️ kubectl context update failed or kubectl not found.[/bold yellow]")
