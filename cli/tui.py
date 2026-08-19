"""
Interactive Terminal UI (TUI) Dashboard for DevOps-God.
"""
import time
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from core.telemetry.collector import get_cluster_state

def make_layout() -> Layout:
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=4),
        Layout(name="main", ratio=1),
        Layout(name="footer", size=3)
    )
    layout["main"].split_row(
        Layout(name="services", ratio=2),
        Layout(name="telemetry", ratio=1)
    )
    return layout

def update_header(state) -> Panel:
    text = Text()
    text.append("[*] DEVOPS-GOD AUTONOMOUS CONTROL PLANE (TUI LIVE MONITOR) [*]\n", style="bold cyan")
    text.append(f"Cluster: {state.cluster_name}  |  K8s: {state.kubernetes_version}  |  Nodes: {state.node_count}  |  SLO: {state.slo_compliance}%  |  Incidents: {state.active_incidents}", style="bold white")
    return Panel(text, border_style="cyan")

def update_services(state) -> Panel:
    table = Table(header_style="bold blue", expand=True, border_style="dim")
    table.add_column("Service", style="bold cyan")
    table.add_column("Namespace", style="dim")
    table.add_column("Status", style="bold")
    table.add_column("Pods", justify="center")
    table.add_column("RPS", justify="right")
    table.add_column("p95 Latency", justify="right")
    table.add_column("Errors", justify="right")

    for name, s in state.services.items():
        st_style = "green"
        if s.status in ["OOMKilled", "CrashLoopBackOff"]:
            st_style = "bold red"
        elif s.status == "Degraded":
            st_style = "bold yellow"

        lat_style = "red" if s.latency_p95_ms > 300 else "white"

        table.add_row(
            s.name,
            s.namespace,
            Text(s.status, style=st_style),
            f"{s.available_replicas}/{s.replicas}",
            f"{int(s.rps)}",
            Text(f"{s.latency_p95_ms}ms", style=lat_style),
            f"{s.error_rate_percent}%"
        )
    return Panel(table, title="[K8s] Microservices Cluster Topology", border_style="blue")

def update_telemetry(state) -> Panel:
    host = state.system_metrics
    table = Table(header_style="bold magenta", expand=True, border_style="dim")
    table.add_column("Host Metric", style="cyan")
    table.add_column("Value", style="bold white")

    table.add_row("CPU Load", f"{host.cpu_percent}%")
    table.add_row("RAM Usage", f"{host.memory_percent}% ({host.memory_used_gb} GB)")
    table.add_row("Disk I/O", f"{host.disk_percent}%")
    table.add_row("Net Sent", f"{host.network_sent_mb} MB")
    table.add_row("Net Recv", f"{host.network_recv_mb} MB")

    return Panel(table, title="[Host] Local Node Telemetry", border_style="magenta")

def update_footer() -> Panel:
    return Panel(
        "[dim]Press [bold white]Ctrl+C[/bold white] to exit | Run [bold cyan]python -m cli.main heal[/bold cyan] for AI SRE fix | Run [bold red]python -m cli.main chaos[/bold red] to inject faults[/dim]",
        border_style="dim"
    )

def run_tui():
    console = Console(legacy_windows=False)
    layout = make_layout()

    with Live(layout, console=console, refresh_per_second=2, screen=True) as live:
        try:
            while True:
                state = get_cluster_state()
                layout["header"].update(update_header(state))
                layout["services"].update(update_services(state))
                layout["telemetry"].update(update_telemetry(state))
                layout["footer"].update(update_footer())
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
