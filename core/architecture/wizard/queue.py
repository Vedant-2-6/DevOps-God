import questionary
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_queue_node(state: TuningState, fp: CodebaseFingerprint, cloud: str) -> TuningState:
    console.print("\n[bold magenta]=== Phase 7: Message Queue & Async Workers ===[/bold magenta]")
    
    if not fp.message_queues:
        console.print("[dim]No message queues detected (RabbitMQ, Kafka, BullMQ, Celery). Skipping.[/dim]")
        return state

    cloud = cloud.lower()
    console.print(f"[bold]Detected Queues:[/bold] {', '.join(fp.message_queues)}")
    
    if "kafka" in fp.message_queues:
        state.queue_service = "event_hubs" if cloud == "azure" else "msk"
    elif "rabbitmq" in fp.message_queues or "celery" in fp.message_queues:
        state.queue_service = "service_bus" if cloud == "azure" else "sqs"
    elif "bullmq" in fp.message_queues:
        state.queue_service = "redis"
        
    if state.queue_service != "redis":
        console.print(f"[green]Auto-selected Queue Service based on cloud: {state.queue_service}[/green]")
        
        deliv_choice = questionary.select(
            "Select Guarantee",
            choices=[
                questionary.Choice("At-least-once (Messages may duplicate, handle idempotently in code)", "at_least_once"),
                questionary.Choice("Exactly-once (Higher cost, strict FIFO)", "exactly_once")
            ]
        ).ask()
        state.queue_delivery = deliv_choice
        
        state.queue_dlq_enabled = questionary.confirm("Enable Dead Letter Queue (DLQ) for failed messages?", default=True).ask()
        state.queue_retention_days = int(questionary.text("Message Retention (Days)", default="7").ask())
        state.queue_visibility_timeout_s = int(questionary.text("Visibility Timeout (Seconds) - should be > longest job", default="30").ask())
    
    scale_choice = questionary.select(
        "Worker Scaling Strategy:",
        choices=[
            questionary.Choice("KEDA (Event-driven auto-scaling based on queue depth)", "keda"),
            questionary.Choice("Fixed count (Manual scaling)", "fixed")
        ]
    ).ask()
    state.queue_worker_scaling = scale_choice
    
    return state
