"""
Command: status - View live cluster topology, golden signals, and host health.
"""
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from core.telemetry.collector import get_cluster_state

def run_status():
    console = Console(legacy_windows=False)
    state = get_cluster_state()

    # Header Panel
    header_text = Text()
    header_text.append("[⚡] DEVOPS-GOD PLATFORM CONTROL PLANE\n", style="bold cyan")
    header_text.append(f"Cluster: {state.cluster_name} | K8s: {state.kubernetes_version} | Nodes: {state.node_count} | Pods: {state.total_pods}\n", style="dim")
    
    slo_style = "bold green" if state.slo_compliance >= 99.9 else "bold red"
    header_text.append(f"SLO Compliance: {state.slo_compliance}% | Active Incidents: {state.active_incidents}", style=slo_style)
    
    console.print(Panel(header_text, border_style="cyan", padding=(1, 2)))

    # Host Metrics Table
    host = state.system_metrics
    host_table = Table(title="[Host] Local Node Telemetry (psutil)", header_style="bold magenta", border_style="dim")
    host_table.add_column("Metric", style="cyan")
    host_table.add_column("Current Value", style="bold white")
    host_table.add_column("Status", style="green")

    host_table.add_row("CPU Utilization", f"{host.cpu_percent}%", "Normal" if host.cpu_percent < 80 else "High")
    host_table.add_row("Memory Allocation", f"{host.memory_percent}% ({host.memory_used_gb} / {host.memory_total_gb} GB)", "Normal" if host.memory_percent < 85 else "High")
    host_table.add_row("Disk Utilization", f"{host.disk_percent}%", "Optimal")
    host_table.add_row("Network I/O", f"Sent: {host.network_sent_mb} MB | Recv: {host.network_recv_mb} MB", "Streaming")
    console.print(host_table)

    # Microservices Golden Signals Table
    svc_table = Table(title="[K8s] Microservices Golden Signals (Prometheus / eBPF)", header_style="bold blue", border_style="dim")
    svc_table.add_column("Service", style="bold cyan")
    svc_table.add_column("Namespace", style="dim")
    svc_table.add_column("Status", style="bold")
    svc_table.add_column("Replicas", justify="center")
    svc_table.add_column("Throughput", justify="right")
    svc_table.add_column("p95 Latency", justify="right")
    svc_table.add_column("p99 Latency", justify="right")
    svc_table.add_column("Error Rate", justify="right")
    svc_table.add_column("SLO Burn", justify="right")

    for name, s in state.services.items():
        status_style = "green"
        if s.status == "OOMKilled" or s.status == "CrashLoopBackOff":
            status_style = "bold red"
        elif s.status == "Degraded":
            status_style = "bold yellow"

        lat_style = "red" if s.latency_p95_ms > 300 else "white"
        err_style = "red" if s.error_rate_percent > 1.0 else "white"

        svc_table.add_row(
            s.name,
            s.namespace,
            Text(s.status, style=status_style),
            f"{s.available_replicas}/{s.replicas}",
            f"{int(s.rps)} RPS",
            Text(f"{s.latency_p95_ms} ms", style=lat_style),
            f"{s.latency_p99_ms} ms",
            Text(f"{s.error_rate_percent}%", style=err_style),
            f"{s.slo_burn_rate}x"
        )

    console.print(svc_table)
