"""
Interactive Terminal UI (TUI) Dashboard for DevOps-God.
Live 4-pane layout:
  ┌─ header ─────────────────────────────────────────┐
  │ title + cluster summary                           │
  ├─ services ──────────┬─ security/cost ─────────────┤
  │ K8s service table   │ security grade + cost       │
  ├─────────────────────┼────────────────────────────┤
  │ host telemetry      │ active incidents / alerts   │
  ├─ docker pane ───────┴────────────────────────────┤
  │ running containers                                │
  ├─ footer ─────────────────────────────────────────┤
  │ keyboard hints                                    │
  └──────────────────────────────────────────────────┘
"""
import time
import shutil
from datetime import datetime
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns

from core.telemetry.collector import get_cluster_state
from core.config import settings


# ---------------------------------------------------------------------------
# Layout builder
# ---------------------------------------------------------------------------

def make_layout() -> Layout:
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=4),
        Layout(name="body", ratio=1),
        Layout(name="docker_pane", size=6),
        Layout(name="footer", size=3),
    )
    layout["body"].split_row(
        Layout(name="left", ratio=3),
        Layout(name="right", ratio=2),
    )
    layout["left"].split_column(
        Layout(name="services", ratio=2),
        Layout(name="telemetry", ratio=1),
    )
    layout["right"].split_column(
        Layout(name="security_cost", ratio=1),
        Layout(name="incidents", ratio=1),
    )
    return layout


# ---------------------------------------------------------------------------
# Pane renderers
# ---------------------------------------------------------------------------

def render_header(state, tick: int) -> Panel:
    spinner_frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    spin = spinner_frames[tick % len(spinner_frames)]
    now = datetime.now().strftime("%H:%M:%S")
    slo_style = "green" if state.slo_compliance >= 99.5 else "yellow" if state.slo_compliance >= 99 else "red"
    inc_style = "red bold" if state.active_incidents > 0 else "green"
    text = Text()
    text.append(f" {spin} ", style="cyan bold")
    text.append("DEVOPS-GOD AUTONOMOUS CONTROL PLANE", style="bold cyan")
    text.append(f"  │  {now}\n", style="dim")
    text.append(
        f" Cluster: {state.cluster_name}  │  K8s {state.kubernetes_version}"
        f"  │  Nodes: {state.node_count}"
        f"  │  Services: {len(state.services)}"
        f"  │  ",
        style="white",
    )
    text.append(f"SLO: {state.slo_compliance}%", style=slo_style + " bold")
    text.append("  │  Incidents: ", style="white")
    text.append(str(state.active_incidents), style=inc_style)
    return Panel(text, border_style="cyan", padding=(0, 1))


def render_services(state) -> Panel:
    table = Table(header_style="bold blue", expand=True, border_style="dim", show_lines=False)
    table.add_column("Service", style="bold cyan", no_wrap=True)
    table.add_column("NS", style="dim", width=10)
    table.add_column("Status", width=14)
    table.add_column("Pods", justify="center", width=5)
    table.add_column("RPS", justify="right", width=6)
    table.add_column("p95 ms", justify="right", width=7)
    table.add_column("Err%", justify="right", width=6)
    table.add_column("Burn", justify="right", width=5)

    for name, s in state.services.items():
        status_style = "green"
        if s.status in ("OOMKilled", "CrashLoopBackOff"):
            status_style = "bold red"
        elif s.status == "Degraded":
            status_style = "bold yellow"

        lat_style = "red" if s.latency_p95_ms > settings.latency_threshold_ms else "white"
        err_style = "red" if s.error_rate_percent > settings.error_rate_threshold_percent else "white"
        burn_style = "red bold" if s.slo_burn_rate > 1.0 else "white"

        table.add_row(
            s.name,
            s.namespace,
            Text(s.status, style=status_style),
            f"{s.available_replicas}/{s.replicas}",
            str(int(s.rps)),
            Text(f"{s.latency_p95_ms}", style=lat_style),
            Text(f"{s.error_rate_percent}%", style=err_style),
            Text(f"{s.slo_burn_rate:.1f}x", style=burn_style),
        )
    return Panel(table, title="[K8s] Service Mesh", border_style="blue", padding=0)


def render_telemetry(state) -> Panel:
    host = state.system_metrics
    cpu_bar = _bar(host.cpu_percent, warn=70, crit=90)
    mem_bar = _bar(host.memory_percent, warn=75, crit=90)
    disk_bar = _bar(host.disk_percent, warn=80, crit=95)

    t = Table(expand=True, border_style="dim", show_header=False, padding=(0, 1))
    t.add_column("metric", style="dim", width=10)
    t.add_column("val", style="white")
    t.add_row("CPU", Text(f"{cpu_bar} {host.cpu_percent}%"))
    t.add_row("RAM", Text(f"{mem_bar} {host.memory_percent}% ({host.memory_used_gb}GB)"))
    t.add_row("Disk", Text(f"{disk_bar} {host.disk_percent}%"))
    t.add_row("Net ↑/↓", f"{host.network_sent_mb}MB / {host.network_recv_mb}MB")
    return Panel(t, title="[Host] Node Metrics", border_style="magenta", padding=0)


def render_security_cost() -> Panel:
    try:
        from core.security.scanner import SecurityScanner
        report = SecurityScanner().scan()
        grade_style = {"A+": "bold green", "A": "green", "B": "yellow", "C": "red"}.get(report.grade, "red")
        sec_text = (
            f"Security Grade: [{grade_style}]{report.grade}[/{grade_style}]  "
            f"Score: {report.posture_score}/100\n"
            f"  CRIT: {report.findings_count.get('CRITICAL',0)}  "
            f"HIGH: {report.findings_count.get('HIGH',0)}  "
            f"MED: {report.findings_count.get('MEDIUM',0)}"
        )
    except Exception:
        sec_text = "Security: [dim]unavailable[/dim]"

    try:
        from core.finops.estimator import CostEstimator
        cost = CostEstimator().estimate_costs()
        cost_text = f"Monthly Cost: [bold yellow]${cost.total_monthly_usd:,.2f}[/bold yellow]  Hourly: ${cost.total_hourly_usd:.3f}"
    except Exception:
        cost_text = "Cost: [dim]unavailable[/dim]"

    body = Text.from_markup(f"{sec_text}\n{cost_text}")
    return Panel(body, title="🛡️ Security & 💰 FinOps", border_style="yellow", padding=(0, 1))


def render_incidents(state) -> Panel:
    try:
        from core.healing.detector import IncidentDetector
        detector = IncidentDetector()
        incidents = detector.scan_for_incidents()
    except Exception:
        incidents = []

    if not incidents:
        body = Text("✅  No active incidents detected", style="green")
    else:
        t = Table(expand=True, border_style="dim", show_header=False, padding=(0, 1))
        t.add_column("sev", width=4)
        t.add_column("title")
        for inc in incidents[:5]:
            sev_style = "bold red" if "P1" in inc.severity else "yellow"
            t.add_column(inc.severity[:2], style=sev_style)
            t.add_row(
                Text(inc.severity[:2], style=sev_style),
                inc.title[:40],
            )
        body = t  # type: ignore

    return Panel(body, title=f"🚨 Incidents ({len(incidents)})", border_style="red" if incidents else "green", padding=(0, 1))


def render_docker() -> Panel:
    if not shutil.which("docker"):
        return Panel("[dim]Docker not available[/dim]", title="🐳 Containers", border_style="dim")

    try:
        from core.infrastructure.docker_runner import DockerRunner
        rows = DockerRunner().list_running()
    except Exception:
        rows = []

    if not rows:
        body = Text("[dim]No running containers[/dim]")
    else:
        t = Table(expand=True, border_style="dim", show_header=True, header_style="bold")
        t.add_column("Name", style="cyan"); t.add_column("Status"); t.add_column("Ports")
        for r in rows[:5]:
            t.add_row(r["name"], r["status"], r["ports"])
        body = t  # type: ignore

    return Panel(body, title=f"🐳 Docker ({len(rows)} running)", border_style="blue", padding=0)


def render_footer() -> Panel:
    return Panel(
        "[dim]"
        "[bold white]Ctrl+C[/bold white] quit  │  "
        "[bold cyan]godops heal[/bold cyan] AI SRE  │  "
        "[bold red]godops chaos[/bold red] inject fault  │  "
        "[bold green]godops local-deploy <dir>[/bold green] deploy container  │  "
        "[bold yellow]godops apply <svc> <change>[/bold yellow] guided pipeline"
        "[/dim]",
        border_style="dim",
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _bar(pct: float, warn: float = 70, crit: float = 90, width: int = 10) -> str:
    filled = int(pct / 100 * width)
    bar = "█" * filled + "░" * (width - filled)
    style = "red" if pct >= crit else "yellow" if pct >= warn else "green"
    return f"[{style}]{bar}[/{style}]"


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run_tui():
    console = Console(legacy_windows=False)
    layout = make_layout()
    tick = 0

    with Live(layout, console=console, refresh_per_second=2, screen=True) as live:
        try:
            while True:
                state = get_cluster_state()
                layout["header"].update(render_header(state, tick))
                layout["services"].update(render_services(state))
                layout["telemetry"].update(render_telemetry(state))
                layout["security_cost"].update(render_security_cost())
                layout["incidents"].update(render_incidents(state))
                layout["docker_pane"].update(render_docker())
                layout["footer"].update(render_footer())
                tick += 1
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
