from rich.prompt import Prompt, Confirm, IntPrompt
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
        state.queue_service = "redis" # Will use the cache service provisioned earlier
        
    if state.queue_service != "redis":
        console.print(f"[green]Auto-selected Queue Service based on cloud: {state.queue_service}[/green]")
        
        console.print("\nDelivery Guarantee:")
        console.print("  [1] At-least-once (Messages may duplicate, handle idempotently in code)")
        console.print("  [2] Exactly-once (Higher cost, strict FIFO)")
        deliv_choice = Prompt.ask("Select Guarantee", choices=["1", "2"], default="1")
        state.queue_delivery = "at_least_once" if deliv_choice == "1" else "exactly_once"
        
        state.queue_dlq_enabled = Confirm.ask("\nEnable Dead Letter Queue (DLQ) for failed messages?", default=True)
        state.queue_retention_days = IntPrompt.ask("Message Retention (Days)", default=7)
        state.queue_visibility_timeout_s = IntPrompt.ask("Visibility Timeout (Seconds) - should be > longest job", default=30)
    
    console.print("\nWorker Scaling Strategy:")
    console.print("  [1] KEDA (Event-driven auto-scaling based on queue depth)")
    console.print("  [2] Fixed count (Manual scaling)")
    scale_choice = Prompt.ask("Select Scaling", choices=["1", "2"], default="1")
    state.queue_worker_scaling = "keda" if scale_choice == "1" else "fixed"
    
    return state
