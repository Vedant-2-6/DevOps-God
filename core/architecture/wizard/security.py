import questionary
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_security_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print("\n[bold magenta]=== Phase 8: Security & Networking ===[/bold magenta]")
    
    net_choice = questionary.select(
        "Network Topology:",
        choices=[
            questionary.Choice("Single VNet/VPC - Standard 3-tier architecture", "single_vnet"),
            questionary.Choice("Hub & Spoke - Enterprise isolation, centralized egress", "hub_spoke"),
            questionary.Choice("Flat Network - Dev/Test only", "flat")
        ]
    ).ask()
    state.network_topology = net_choice
    
    sec_choices = [
        questionary.Choice("Key Vault / Secrets Manager (Recommended) - Managed service", "key_vault"),
        questionary.Choice("Environment Variables - Not recommended for prod", "env_vars")
    ]
    if state.compute_model == "aks":
        sec_choices.insert(1, questionary.Choice("Kubernetes Secrets - Native K8s", "k8s_secrets"))
        
    sec_choice = questionary.select("Select Secrets Manager", choices=sec_choices).ask()
    state.secrets_management = sec_choice
    
    id_choice = questionary.select(
        "Identity & Access:",
        choices=[
            questionary.Choice("Managed Identity / IAM Roles (Passwordless, Zero-trust)", "managed_identity"),
            questionary.Choice("Service Principal / Static Credentials", "service_principal")
        ]
    ).ask()
    state.identity_mode = id_choice
    
    state.bastion_enabled = questionary.confirm("Provision Bastion Host for secure SSH/RDP into private subnets?", default=False).ask()
    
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
