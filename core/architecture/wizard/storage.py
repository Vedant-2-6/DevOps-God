import questionary
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_storage_node(state: TuningState, fp: CodebaseFingerprint, cloud: str) -> TuningState:
    console.print("\n[bold magenta]=== Phase 6: Storage & Object Store Tuning ===[/bold magenta]")
    
    if not fp.has_file_uploads and not fp.uses_cloud_storage_sdk:
        console.print("[dim]No file uploads or cloud storage SDK detected in codebase.[/dim]")
        needs_storage = questionary.confirm("Do you want to provision Object Storage (e.g. S3/Blob) anyway?", default=False).ask()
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
    
    tier_choice = questionary.select(
        "Select Storage Tier",
        choices=[
            questionary.Choice("Hot Tier - Frequent reads/writes (user profile photos, assets)", "hot"),
            questionary.Choice("Cool Tier - Infrequent access (weekly backups, logs)", "cool"),
            questionary.Choice("Archive Tier - Rare access (compliance records)", "archive"),
            questionary.Choice("Intelligent Tiering - Auto-moves based on access patterns", "intelligent")
        ]
    ).ask()
    state.storage_tier = tier_choice
    
    state.storage_versioning = questionary.confirm("Enable Blob/Object Versioning? (Protects against accidental overwrites)", default=False).ask()
    
    if questionary.confirm("Enable Soft Delete?", default=True).ask():
        state.storage_soft_delete_days = int(questionary.text("Soft Delete Retention (Days)", default="14").ask())
    else:
        state.storage_soft_delete_days = 0
        
    net_choice = questionary.select(
        "Network Access Security:",
        choices=[
            questionary.Choice("Private Endpoint ONLY (No public internet access, max security)", "private_endpoint"),
            questionary.Choice("VNet/VPC Firewall (Allow from specific subnets only)", "vnet_firewall"),
            questionary.Choice("Public Access (Required if serving public images without a CDN)", "public")
        ]
    ).ask()
    state.storage_network_mode = net_choice
    
    if state.storage_network_mode == "public":
        access_choice = questionary.select(
            "Public Access Level:",
            choices=[
                questionary.Choice("Blob level (URLs are public, listing is blocked)", "blob"),
                questionary.Choice("Container level (Listing is public)", "container"),
                questionary.Choice("Private (Only via SAS token / signed URLs)", "private")
            ]
        ).ask()
        state.storage_public_access_level = access_choice
    else:
        state.storage_public_access_level = "private"
        
    state.storage_cdn_enabled = questionary.confirm("Attach a CDN directly to this storage bucket?", default=False).ask()

    return state
