from rich.prompt import Prompt, Confirm
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_monitoring_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print("\n[bold magenta]=== Phase 9: Observability & Monitoring ===[/bold magenta]")
    
    console.print("Select Monitoring Stack:")
    console.print("  [1] Cloud-Native (Azure Monitor / CloudWatch) - Fully managed")
    console.print("  [2] Prometheus + Grafana - Open source, zero licensing")
    console.print("  [3] Datadog / APM - Best DX, high cost")
    mon_choice = Prompt.ask("Stack", choices=["1", "2", "3"], default="1")
    state.monitoring_stack = {"1": "cloud_native", "2": "prometheus_grafana", "3": "datadog"}[mon_choice]
    
    console.print("\nAlerting Strategy:")
    console.print("  [1] Email Alerts (CPU > 80%, Errors > 5%)")
    console.print("  [2] Webhook (Slack/PagerDuty/OpsGenie)")
    console.print("  [3] None (Dev environments)")
    alert_choice = Prompt.ask("Select Alerting", choices=["1", "2", "3"], default="1")
    state.alerting_mode = {"1": "email", "2": "webhook", "3": "none"}[alert_choice]
    
    state.sla_dashboard = Confirm.ask("\nGenerate SLA & SLI Dashboard configs?", default=True)

    return state
