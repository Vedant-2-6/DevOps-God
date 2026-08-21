from rich.prompt import Prompt, Confirm
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_security_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print("\n[bold magenta]=== Phase 8: Security & Networking ===[/bold magenta]")
    
    console.print("Network Topology:")
    console.print("  [1] Single VNet/VPC - Standard 3-tier architecture")
    console.print("  [2] Hub & Spoke - Enterprise isolation, centralized egress")
    console.print("  [3] Flat Network - Dev/Test only")
    net_choice = Prompt.ask("Select Topology", choices=["1", "2", "3"], default="1")
    state.network_topology = {"1": "single_vnet", "2": "hub_spoke", "3": "flat"}[net_choice]
    
    console.print("\nSecrets Management:")
    console.print("  [1] Key Vault / Secrets Manager (Recommended) - Managed service")
    if state.compute_model == "aks":
        console.print("  [2] Kubernetes Secrets - Native K8s")
    console.print("  [3] Environment Variables - Not recommended for prod")
    
    sec_choices = ["1", "2", "3"] if state.compute_model == "aks" else ["1", "3"]
    sec_choice = Prompt.ask("Select Secrets Manager", choices=sec_choices, default="1")
    state.secrets_management = {"1": "key_vault", "2": "k8s_secrets", "3": "env_vars"}[sec_choice]
    
    console.print("\nIdentity & Access:")
    console.print("  [1] Managed Identity / IAM Roles (Passwordless, Zero-trust)")
    console.print("  [2] Service Principal / Static Credentials")
    id_choice = Prompt.ask("Select Identity Mode", choices=["1", "2"], default="1")
    state.identity_mode = "managed_identity" if id_choice == "1" else "service_principal"
    
    state.bastion_enabled = Confirm.ask("\nProvision Bastion Host for secure SSH/RDP into private subnets?", default=False)
    
    # Calculate required Private DNS zones
    zones = []
    if state.db_private_endpoint:
        zones.append("privatelink.database")
    if state.cache_private_endpoint:
        zones.append("privatelink.redis")
    if state.storage_network_mode == "private_endpoint":
        zones.append("privatelink.blob")
        
    state.private_dns_zones = zones
    if zones:
        console.print(f"[dim]Auto-configured {len(zones)} Private DNS Zones based on previous private endpoint choices.[/dim]")

    return state
