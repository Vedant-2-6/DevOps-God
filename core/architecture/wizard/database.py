import questionary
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
    
    if "mongodb" in fp.databases:
        console.print("\n[bold]Detected: MongoDB[/bold]")
        if cloud == "azure":
            choice = questionary.select(
                "Select Service",
                choices=[
                    questionary.Choice("Azure Cosmos DB for MongoDB vCore (Recommended for Azure)", "cosmos_mongo"),
                    questionary.Choice("MongoDB Atlas (Cross-cloud)", "atlas"),
                    questionary.Choice("Self-managed MongoDB on VM", "vm_mongo")
                ]
            ).ask()
            state.db_service = choice
        elif cloud == "aws":
            choice = questionary.select(
                "Select Service",
                choices=[
                    questionary.Choice("Amazon DocumentDB (MongoDB API)", "documentdb"),
                    questionary.Choice("MongoDB Atlas (Cross-cloud)", "atlas")
                ]
            ).ask()
            state.db_service = choice
        else:
            state.db_service = "atlas"
            
        state.db_replication_mode = questionary.select(
            "MongoDB Replication Mode",
            choices=[
                questionary.Choice("Replica Set (3 nodes) - Production default", "replica_set"),
                questionary.Choice("Standalone - Dev/Test only", "standalone"),
                questionary.Choice("Sharded Cluster - High scale", "sharded")
            ]
        ).ask()

    elif "postgresql" in fp.databases:
        console.print("\n[bold]Detected: PostgreSQL[/bold]")
        if cloud == "aws":
            choice = questionary.select(
                "Select Service",
                choices=[
                    questionary.Choice("Amazon Aurora PostgreSQL Serverless v2 (Recommended)", "aurora_postgres"),
                    questionary.Choice("Amazon RDS for PostgreSQL", "rds_postgres")
                ]
            ).ask()
            state.db_service = choice
        elif cloud == "azure":
            state.db_service = "flexible_postgres"
            console.print("[green]Auto-selected: Azure Database for PostgreSQL Flexible Server[/green]")
        
        state.db_ha_mode = questionary.select(
            "High Availability (HA) Mode",
            choices=[
                questionary.Choice("Zone-redundant HA (Auto-failover across AZs)", "zone_redundant"),
                questionary.Choice("Same-zone standby", "same_zone"),
                questionary.Choice("No HA (Dev/Test)", "none")
            ]
        ).ask()
        
        state.db_read_replicas = int(questionary.text("Number of Read Replicas (for reporting/scale)", default="0").ask())

    elif "mysql" in fp.databases:
        console.print("\n[bold]Detected: MySQL[/bold]")
        state.db_service = f"{cloud}_mysql"
        
        state.db_ha_mode = questionary.select(
            "High Availability (HA) Mode",
            choices=[
                questionary.Choice("Zone-redundant HA", "zone_redundant"),
                questionary.Choice("No HA", "none")
            ]
        ).ask()

    if state.db_service:
        state.db_backup_days = int(questionary.text("Backup Retention (Days)", default="7").ask())
        state.db_private_endpoint = questionary.confirm("Use Private Endpoints? (Disables public internet access to DB)", default=True).ask()
        if state.db_private_endpoint:
            console.print("[green]✅ Private Endpoint selected. Database will only be accessible from within the VNet/VPC.[/green]")

    if "redis" in fp.databases:
        console.print("\n[bold]Detected: Redis[/bold]")
        cache_choice = questionary.select(
            "Select Cache Service",
            choices=[
                questionary.Choice("Managed Cloud Redis (Azure Cache / AWS ElastiCache / Memorystore)", "managed_redis"),
                questionary.Choice("Upstash Redis (Serverless)", "upstash")
            ]
        ).ask()
        state.cache_service = cache_choice
        
        default_persist = "aof" if "bullmq" in fp.message_queues else "none"
        state.cache_persistence = questionary.select(
            "Persistence Mode",
            choices=[
                questionary.Choice("None (Pure cache, data lost on restart)", "none"),
                questionary.Choice("RDB (Periodic snapshots)", "rdb"),
                questionary.Choice("AOF (Append-only, fully durable - required if used as message broker)", "aof")
            ],
            default=default_persist
        ).ask()
        
        default_evict = "noeviction" if "bullmq" in fp.message_queues else "allkeys-lru"
        state.cache_eviction = questionary.select(
            "Eviction Policy",
            choices=[
                questionary.Choice("allkeys-lru (Standard cache)", "allkeys-lru"),
                questionary.Choice("noeviction (Required if Redis is used as a primary queue store)", "noeviction")
            ],
            default=default_evict
        ).ask()

        state.cache_private_endpoint = questionary.confirm("Use Private Endpoint for Cache?", default=True).ask()

    return state
