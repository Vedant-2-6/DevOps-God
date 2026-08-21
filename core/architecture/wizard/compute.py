import questionary
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_compute_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print(f"\n[dim]Detected Compute Profile: {fp.recommended_vcpu} vCPU, {fp.recommended_memory_mb} MB RAM[/dim]")
    
    if fp.needs_gpu:
        console.print("[bold yellow]⚠️ GPU/ML Workload Detected (TensorFlow/PyTorch). Restricting to GPU instances.[/bold yellow]")
        state.compute_model = "vm"
        state.compute_vcpu = 4.0
        state.compute_memory_mb = 16384
        console.print("[green]Auto-selected: GPU Virtual Machine (NC-series equivalent).[/green]")
    
    elif not fp.container_ready:
        console.print("[bold yellow]⚠️ Legacy/Non-containerizable app detected (e.g., raw Java WAR).[/bold yellow]")
        
        choice = questionary.select(
            "Select Compute Model",
            choices=[
                questionary.Choice("Virtual Machine Scale Set (Auto-scaling VMs) [Recommended]", "vmss"),
                questionary.Choice("Virtual Machine (Single, Dev/Test)", "vm")
            ]
        ).ask()
        state.compute_model = choice
        
    else:
        # Standard Container-ready Path
        choices = [
            questionary.Choice("Container Apps (Serverless) - Scale-to-zero, event-driven", "container_app"),
            questionary.Choice("App Service (PaaS) - Always-on, simple deployment", "app_service"),
            questionary.Choice("Virtual Machine Scale Set - Full OS control, auto-scaling", "vmss"),
            questionary.Choice("Managed Kubernetes (AKS/EKS/GKE) - Microservices, full control", "aks"),
            questionary.Choice("Virtual Machine (Single) - Dev/Test only, no HA", "vm")
        ]
        if fp.has_websockets:
            console.print("[yellow]⚠️ Note: WebSockets detected. Sticky sessions will be auto-configured if using Container Apps.[/yellow]")
        if fp.has_grpc:
            console.print("[yellow]⚠️ Note: gRPC detected. Requires HTTP/2 configuration on App Service/Containers.[/yellow]")
            
        choice = questionary.select("Select Compute Model", choices=choices).ask()
        state.compute_model = choice

    # 2. Select Scaling Strategy
    if state.compute_model not in ["vm"]:
        scale_choice = questionary.select(
            "What scaling strategy fits your expected traffic?",
            choices=[
                questionary.Choice("Burstable / Dev-Grade (0-3 replicas, cost-optimized)", "burstable"),
                questionary.Choice("Standard Production (2-10 replicas)", "standard"),
                questionary.Choice("High Availability HA (Min 3 replicas, multi-AZ)", "ha"),
                questionary.Choice("Custom Manual Definition", "custom")
            ]
        ).ask()
        
        if scale_choice == "burstable":
            state.compute_scaling = "burstable"
            state.compute_min_instances = 0 if state.compute_model == "container_app" else 1
            state.compute_max_instances = 3
        elif scale_choice == "standard":
            state.compute_scaling = "standard"
            state.compute_min_instances = 2
            state.compute_max_instances = 10
        elif scale_choice == "ha":
            state.compute_scaling = "ha"
            state.compute_min_instances = 3
            state.compute_max_instances = 20
        else:
            state.compute_scaling = "custom"
            state.compute_min_instances = int(questionary.text("Minimum instances", default="2").ask())
            state.compute_max_instances = int(questionary.text("Maximum instances", default="10").ask())
            state.compute_target_cpu_pct = int(questionary.text("Target CPU scaling percentage", default="75").ask())
    else:
        state.compute_scaling = "none"
        state.compute_min_instances = 1
        state.compute_max_instances = 1

    return state
