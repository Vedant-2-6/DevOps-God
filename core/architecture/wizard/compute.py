from rich.prompt import Prompt, IntPrompt
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_compute_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print(f"\n[dim]Detected Compute Profile: {fp.recommended_vcpu} vCPU, {fp.recommended_memory_mb} MB RAM[/dim]")
    
    # 1. Select Compute Model
    choices = ["1", "2", "3", "4", "5"]
    
    if fp.needs_gpu:
        console.print("[bold yellow]⚠️ GPU/ML Workload Detected (TensorFlow/PyTorch). Restricting to GPU instances.[/bold yellow]")
        state.compute_model = "vm"
        state.compute_vcpu = 4.0
        state.compute_memory_mb = 16384
        console.print("[green]Auto-selected: GPU Virtual Machine (NC-series equivalent).[/green]")
    
    elif not fp.container_ready:
        console.print("[bold yellow]⚠️ Legacy/Non-containerizable app detected (e.g., raw Java WAR).[/bold yellow]")
        console.print("Recommending Virtual Machine Scale Sets (VMSS) over PaaS/Serverless.")
        
        console.print("  [1] Virtual Machine Scale Set (Auto-scaling VMs)")
        console.print("  [2] Virtual Machine (Single, Dev/Test)")
        
        choice = Prompt.ask("Select Compute Model", choices=["1", "2"], default="1")
        state.compute_model = "vmss" if choice == "1" else "vm"
        
    else:
        # Standard Container-ready Path
        console.print("How do you want to HOST the backend?")
        console.print("  [1] Container Apps (Serverless) - Scale-to-zero, event-driven")
        if fp.has_websockets:
            console.print("      [yellow]⚠️ Note: WebSockets detected. Sticky sessions will be auto-configured.[/yellow]")
            
        console.print("  [2] App Service (PaaS) - Always-on, simple deployment")
        if fp.has_grpc:
            console.print("      [yellow]⚠️ Note: gRPC detected. Requires HTTP/2 configuration.[/yellow]")
            
        console.print("  [3] Virtual Machine Scale Set - Full OS control, auto-scaling")
        console.print("  [4] Managed Kubernetes (AKS/EKS/GKE) - Microservices, full control")
        console.print("  [5] Virtual Machine (Single) - Dev/Test only, no HA")
        
        choice = Prompt.ask("Select Compute Model", choices=choices, default="1")
        model_map = {"1": "container_app", "2": "app_service", "3": "vmss", "4": "aks", "5": "vm"}
        state.compute_model = model_map[choice]

    # 2. Select Scaling Strategy
    if state.compute_model not in ["vm"]:  # Single VM doesn't scale
        console.print("\nWhat scaling strategy fits your expected traffic?")
        console.print("  [1] Burstable / Dev-Grade (0-3 replicas, cost-optimized)")
        console.print("  [2] Standard Production (2-10 replicas)")
        console.print("  [3] High Availability HA (Min 3 replicas, multi-AZ)")
        console.print("  [4] Custom Manual Definition")
        
        scale_choice = Prompt.ask("Select Scaling Strategy", choices=["1", "2", "3", "4"], default="2")
        
        if scale_choice == "1":
            state.compute_scaling = "burstable"
            state.compute_min_instances = 0 if state.compute_model == "container_app" else 1
            state.compute_max_instances = 3
        elif scale_choice == "2":
            state.compute_scaling = "standard"
            state.compute_min_instances = 2
            state.compute_max_instances = 10
        elif scale_choice == "3":
            state.compute_scaling = "ha"
            state.compute_min_instances = 3
            state.compute_max_instances = 20
        else:
            state.compute_scaling = "custom"
            state.compute_min_instances = IntPrompt.ask("Minimum instances", default=2)
            state.compute_max_instances = IntPrompt.ask("Maximum instances", default=10)
            state.compute_target_cpu_pct = IntPrompt.ask("Target CPU scaling percentage", default=75)
    else:
        state.compute_scaling = "none"
        state.compute_min_instances = 1
        state.compute_max_instances = 1

    return state
