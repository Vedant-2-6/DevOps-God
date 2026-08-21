from rich.prompt import Prompt, Confirm, IntPrompt
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_storage_node(state: TuningState, fp: CodebaseFingerprint, cloud: str) -> TuningState:
    console.print("\n[bold magenta]=== Phase 6: Storage & Object Store Tuning ===[/bold magenta]")
    
    if not fp.has_file_uploads and not fp.uses_cloud_storage_sdk:
        console.print("[dim]No file uploads or cloud storage SDK detected in codebase.[/dim]")
        needs_storage = Confirm.ask("Do you want to provision Object Storage (e.g. S3/Blob) anyway?", default=False)
        if not needs_storage:
            return state

    cloud = cloud.lower()
    if cloud == "azure":
        state.storage_service = "azure_blob"
    elif cloud == "aws":
        state.storage_service = "s3"
    elif cloud == "gcp":
        state.storage_service = "gcs"
    else:
        state.storage_service = "minio"
        
    console.print(f"[green]Auto-selected Object Storage Service based on cloud: {state.storage_service}[/green]")
    
    console.print("\nWhat is the primary use case for your storage?")
    console.print("  [1] Hot Tier - Frequent reads/writes (user profile photos, assets)")
    console.print("  [2] Cool Tier - Infrequent access (weekly backups, logs)")
    console.print("  [3] Archive Tier - Rare access (compliance records)")
    console.print("  [4] Intelligent Tiering - Auto-moves based on access patterns")
    tier_choice = Prompt.ask("Select Storage Tier", choices=["1", "2", "3", "4"], default="1")
    state.storage_tier = {"1": "hot", "2": "cool", "3": "archive", "4": "intelligent"}[tier_choice]
    
    state.storage_versioning = Confirm.ask("\nEnable Blob/Object Versioning? (Protects against accidental overwrites)", default=False)
    
    if Confirm.ask("Enable Soft Delete?", default=True):
        state.storage_soft_delete_days = IntPrompt.ask("Soft Delete Retention (Days)", default=14)
    else:
        state.storage_soft_delete_days = 0
        
    console.print("\nNetwork Access Security:")
    console.print("  [1] Private Endpoint ONLY (No public internet access, max security)")
    console.print("  [2] VNet/VPC Firewall (Allow from specific subnets only)")
    console.print("  [3] Public Access (Required if serving public images without a CDN)")
    net_choice = Prompt.ask("Select Network Mode", choices=["1", "2", "3"], default="1")
    state.storage_network_mode = {"1": "private_endpoint", "2": "vnet_firewall", "3": "public"}[net_choice]
    
    if state.storage_network_mode == "public":
        console.print("\nPublic Access Level:")
        console.print("  [1] Blob level (URLs are public, listing is blocked)")
        console.print("  [2] Container level (Listing is public)")
        console.print("  [3] Private (Only via SAS token / signed URLs)")
        access_choice = Prompt.ask("Select Access Level", choices=["1", "2", "3"], default="1")
        state.storage_public_access_level = {"1": "blob", "2": "container", "3": "private"}[access_choice]
    else:
        state.storage_public_access_level = "private"
        
    state.storage_cdn_enabled = Confirm.ask("\nAttach a CDN directly to this storage bucket?", default=False)

    return state
