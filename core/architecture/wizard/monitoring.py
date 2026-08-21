import questionary
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_monitoring_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print("\n[bold magenta]=== Phase 9: Observability & Monitoring ===[/bold magenta]")
    
    mon_choice = questionary.select(
        "Select Monitoring Stack:",
        choices=[
            questionary.Choice("Cloud-Native (Azure Monitor / CloudWatch) - Fully managed", "cloud_native"),
            questionary.Choice("Prometheus + Grafana - Open source, zero licensing", "prometheus_grafana"),
            questionary.Choice("Datadog / APM - Best DX, high cost", "datadog")
        ]
    ).ask()
    state.monitoring_stack = mon_choice
    
    alert_choice = questionary.select(
        "Alerting Strategy:",
        choices=[
            questionary.Choice("Email Alerts (CPU > 80%, Errors > 5%)", "email"),
            questionary.Choice("Webhook (Slack/PagerDuty/OpsGenie)", "webhook"),
            questionary.Choice("None (Dev environments)", "none")
        ]
    ).ask()
    state.alerting_mode = alert_choice
    
    state.sla_dashboard = questionary.confirm("Generate SLA & SLI Dashboard configs?", default=True).ask()

    return state
