from rich.prompt import Prompt, Confirm, IntPrompt
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_database_node(state: TuningState, fp: CodebaseFingerprint, cloud: str) -> TuningState:
    console.print("\n[bold magenta]=== Phase 5: Database & Cache Tuning ===[/bold magenta]")
    
    if not fp.databases:
        console.print("[dim]No databases detected in codebase. Skipping.[/dim]")
        return state

    cloud = cloud.lower()
    
    # 1. Main Database
    if "mongodb" in fp.databases:
        console.print("\n[bold]Detected: MongoDB[/bold]")
        if cloud == "azure":
            console.print("  [1] Azure Cosmos DB for MongoDB vCore (Recommended for Azure)")
            console.print("  [2] MongoDB Atlas (Cross-cloud)")
            console.print("  [3] Self-managed MongoDB on VM")
            choice = Prompt.ask("Select Service", choices=["1", "2", "3"], default="1")
            state.db_service = {"1": "cosmos_mongo", "2": "atlas", "3": "vm_mongo"}[choice]
        elif cloud == "aws":
            console.print("  [1] Amazon DocumentDB (MongoDB API)")
            console.print("  [2] MongoDB Atlas (Cross-cloud)")
            choice = Prompt.ask("Select Service", choices=["1", "2"], default="1")
            state.db_service = {"1": "documentdb", "2": "atlas"}[choice]
        else:
            state.db_service = "atlas"
            
        console.print("\nMongoDB Replication Mode:")
        console.print("  [1] Replica Set (3 nodes) - Production default")
        console.print("  [2] Standalone - Dev/Test only")
        console.print("  [3] Sharded Cluster - High scale")
        state.db_replication_mode = {"1": "replica_set", "2": "standalone", "3": "sharded"}[Prompt.ask("Select Replication", choices=["1", "2", "3"], default="1")]

    elif "postgresql" in fp.databases:
        console.print("\n[bold]Detected: PostgreSQL[/bold]")
        if cloud == "aws":
            console.print("  [1] Amazon Aurora PostgreSQL Serverless v2 (Recommended)")
            console.print("  [2] Amazon RDS for PostgreSQL")
            choice = Prompt.ask("Select Service", choices=["1", "2"], default="1")
            state.db_service = "aurora_postgres" if choice == "1" else "rds_postgres"
        elif cloud == "azure":
            state.db_service = "flexible_postgres"
            console.print("[green]Auto-selected: Azure Database for PostgreSQL Flexible Server[/green]")
        
        console.print("\nHigh Availability (HA) Mode:")
        console.print("  [1] Zone-redundant HA (Auto-failover across AZs)")
        console.print("  [2] Same-zone standby")
        console.print("  [3] No HA (Dev/Test)")
        state.db_ha_mode = {"1": "zone_redundant", "2": "same_zone", "3": "none"}[Prompt.ask("Select HA Mode", choices=["1", "2", "3"], default="1")]
        
        state.db_read_replicas = IntPrompt.ask("\nNumber of Read Replicas (for reporting/scale)", default=0)

    elif "mysql" in fp.databases:
        console.print("\n[bold]Detected: MySQL[/bold]")
        state.db_service = f"{cloud}_mysql" # Simplified mapping for now
        
        console.print("\nHigh Availability (HA) Mode:")
        console.print("  [1] Zone-redundant HA")
        console.print("  [2] No HA")
        state.db_ha_mode = "zone_redundant" if Prompt.ask("Select HA Mode", choices=["1", "2"], default="1") == "1" else "none"

    # Common DB internals
    if state.db_service:
        state.db_backup_days = IntPrompt.ask("\nBackup Retention (Days)", default=7)
        state.db_private_endpoint = Confirm.ask("Use Private Endpoints? (Disables public internet access to DB)", default=True)
        if state.db_private_endpoint:
            console.print("[green]✅ Private Endpoint selected. Database will only be accessible from within the VNet/VPC.[/green]")

    # 2. Redis / Cache
    if "redis" in fp.databases:
        console.print("\n[bold]Detected: Redis[/bold]")
        console.print("  [1] Managed Cloud Redis (Azure Cache / AWS ElastiCache / Memorystore)")
        console.print("  [2] Upstash Redis (Serverless)")
        cache_choice = Prompt.ask("Select Cache Service", choices=["1", "2"], default="1")
        state.cache_service = "managed_redis" if cache_choice == "1" else "upstash"
        
        console.print("\nPersistence Mode:")
        console.print("  [1] None (Pure cache, data lost on restart)")
        console.print("  [2] RDB (Periodic snapshots)")
        console.print("  [3] AOF (Append-only, fully durable - required if used as message broker)")
        
        default_persist = "3" if "bullmq" in fp.message_queues else "1"
        persist_choice = Prompt.ask("Select Persistence", choices=["1", "2", "3"], default=default_persist)
        state.cache_persistence = {"1": "none", "2": "rdb", "3": "aof"}[persist_choice]
        
        console.print("\nEviction Policy:")
        console.print("  [1] allkeys-lru (Standard cache)")
        console.print("  [2] noeviction (Required if Redis is used as a primary queue store)")
        evict_choice = Prompt.ask("Select Eviction", choices=["1", "2"], default="2" if "bullmq" in fp.message_queues else "1")
        state.cache_eviction = "allkeys-lru" if evict_choice == "1" else "noeviction"

        state.cache_private_endpoint = Confirm.ask("\nUse Private Endpoint for Cache?", default=True)

    return state
