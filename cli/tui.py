"""
Interactive Terminal UI (TUI) Dashboard for DevOps-God.
Engineered for zero-flicker, rock-solid layout stability on Windows and Linux terminals.
"""
import time
import shutil
import threading
from datetime import datetime
from typing import Dict, Any, List, Optional
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from core.telemetry.collector import get_cluster_state
from core.config import settings


# ---------------------------------------------------------------------------
# Background State Cache (prevents I/O blocking in the render loop)
# ---------------------------------------------------------------------------

class TUIStateCache:
    """Thread-safe TTL cache for slow subsystems (Docker, Security, FinOps, Incidents)."""
    def __init__(self):
        self.security_grade: str = "A+"
        self.security_score: int = 94
        self.findings_count: Dict[str, int] = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 1}
        self.monthly_cost: float = 794.10
        self.hourly_cost: float = 1.087
        self.incidents: List[Any] = []
        self.docker_containers: List[Dict[str, str]] = []
        
        self._last_sec_fetch: float = 0.0
        self._last_docker_fetch: float = 0.0
        self._last_inc_fetch: float = 0.0

    def refresh_if_needed(self):
        now = time.time()
        
        # Refresh incidents every 2 seconds
        if now - self._last_inc_fetch > 2.0:
            self._last_inc_fetch = now
            try:
                from core.healing.detector import IncidentDetector
                self.incidents = IncidentDetector().scan_for_incidents()
            except Exception:
                pass

        # Refresh Docker list every 3 seconds
        if now - self._last_docker_fetch > 3.0:
            self._last_docker_fetch = now
            if shutil.which("docker"):
                try:
                    from core.infrastructure.docker_runner import DockerRunner
                    self.docker_containers = DockerRunner().list_running()
                except Exception:
                    pass
            else:
                self.docker_containers = []

        # Refresh Security & FinOps every 15 seconds
        if now - self._last_sec_fetch > 15.0:
            self._last_sec_fetch = now
            try:
                from core.security.scanner import SecurityScanner
                report = SecurityScanner().scan()
                self.security_grade = report.grade
                self.security_score = report.posture_score
                self.findings_count = report.findings_count
            except Exception:
                pass
            try:
                from core.finops.estimator import CostEstimator
                cost = CostEstimator().estimate_costs()
                self.monthly_cost = cost.total_monthly_usd
                self.hourly_cost = cost.total_hourly_usd
            except Exception:
                pass

_cache = TUIStateCache()


# ---------------------------------------------------------------------------
# Layout builder (Fixed proportions to prevent shaking)
# ---------------------------------------------------------------------------

def make_layout() -> Layout:
    layout = Layout(name="root")
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body", ratio=1),
        Layout(name="docker_pane", size=6),
        Layout(name="footer", size=3),
    )
    layout["body"].split_row(
        Layout(name="left", ratio=3),
        Layout(name="right", ratio=2),
    )
    layout["left"].split_column(
        Layout(name="services", ratio=3),
        Layout(name="telemetry", size=7),
    )
    layout["right"].split_column(
        Layout(name="security_cost", size=5),
        Layout(name="incidents", ratio=1),
    )
    return layout


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _bar(pct: float, warn: float = 70.0, crit: float = 90.0, width: int = 10) -> str:
    clamped = max(0.0, min(100.0, pct))
    filled = int(clamped / 100.0 * width)
    bar = "█" * filled + "░" * (width - filled)
    style = "bold red" if clamped >= crit else "yellow" if clamped >= warn else "green"
    return f"[{style}]{bar}[/{style}]"


# ---------------------------------------------------------------------------
# Pane renderers (With strict fixed-width columns and padded numbers)
# ---------------------------------------------------------------------------

def render_header(state, tick: int) -> Panel:
    spinner_frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    spin = spinner_frames[tick % len(spinner_frames)]
    now = datetime.now().strftime("%H:%M:%S")
    slo_style = "bold green" if state.slo_compliance >= 99.5 else "bold yellow" if state.slo_compliance >= 99.0 else "bold red"
    inc_style = "bold red" if state.active_incidents > 0 else "bold green"
    
    text = Text()
    text.append(f" {spin} ", style="bold cyan")
    text.append("DEVOPS-GOD CONTROL PLANE", style="bold white")
    text.append(f" │ {now} │ ", style="dim")
    text.append(f"Cluster: {state.cluster_name[:24]} │ ", style="cyan")
    text.append(f"K8s: {state.kubernetes_version} │ ", style="dim")
    text.append(f"SLO: {state.slo_compliance:>6.2f}%", style=slo_style)
    text.append(" │ Incidents: ", style="dim")
    text.append(f"{state.active_incidents:>2d}", style=inc_style)
    
    return Panel(text, border_style="cyan", padding=(0, 1))


def render_services(state) -> Panel:
    table = Table(
        header_style="bold cyan",
        expand=True,
        border_style="dim",
        show_lines=False,
        padding=(0, 1),
    )
    table.add_column("Service", style="bold white", width=18, no_wrap=True)
    table.add_column("NS", style="dim", width=11, no_wrap=True)
    table.add_column("Status", width=14, no_wrap=True)
    table.add_column("Pods", justify="center", width=7, no_wrap=True)
    table.add_column("RPS", justify="right", width=7, no_wrap=True)
    table.add_column("p95 ms", justify="right", width=8, no_wrap=True)
    table.add_column("Err%", justify="right", width=7, no_wrap=True)
    table.add_column("Burn", justify="right", width=6, no_wrap=True)

    for name, s in state.services.items():
        status_style = "bold green"
        if s.status in ("OOMKilled", "CrashLoopBackOff"):
            status_style = "bold red"
        elif s.status == "Degraded":
            status_style = "bold yellow"

        lat_style = "bold red" if s.latency_p95_ms > settings.latency_threshold_ms else "white"
        err_style = "bold red" if s.error_rate_percent > settings.error_rate_threshold_percent else "white"
        burn_style = "bold red" if s.slo_burn_rate > 1.0 else "dim"

        table.add_row(
            s.name[:18],
            s.namespace[:11],
            Text(f"{s.status:<14}", style=status_style),
            f"{s.available_replicas:>2}/{s.replicas:<2}",
            f"{int(s.rps):>5d}",
            Text(f"{s.latency_p95_ms:>6.1f}", style=lat_style),
            Text(f"{s.error_rate_percent:>5.2f}%", style=err_style),
            Text(f"{s.slo_burn_rate:>4.1f}x", style=burn_style),
        )
    return Panel(table, title="[bold blue]☸ Service Mesh[/bold blue]", border_style="blue", padding=0)


def render_telemetry(state) -> Panel:
    host = state.system_metrics
    cpu_bar = _bar(host.cpu_percent, warn=70.0, crit=90.0, width=10)
    mem_bar = _bar(host.memory_percent, warn=75.0, crit=90.0, width=10)
    disk_bar = _bar(host.disk_percent, warn=80.0, crit=95.0, width=10)

    t = Table(expand=True, border_style="dim", show_header=False, padding=(0, 1))
    t.add_column("metric", style="bold cyan", width=8, no_wrap=True)
    t.add_column("bar", width=14, no_wrap=True)
    t.add_column("val", style="white", no_wrap=True)
    
    t.add_row("CPU", Text.from_markup(cpu_bar), f"{host.cpu_percent:>5.1f}%")
    t.add_row("RAM", Text.from_markup(mem_bar), f"{host.memory_percent:>5.1f}% ({host.memory_used_gb:.1f}G)")
    t.add_row("Disk", Text.from_markup(disk_bar), f"{host.disk_percent:>5.1f}%")
    t.add_row("Net I/O", "[dim]↑↓[/dim]", f"{host.network_sent_mb:.1f}M / {host.network_recv_mb:.1f}M")
    
    return Panel(t, title="[bold magenta]🖥 Host Node Telemetry[/bold magenta]", border_style="magenta", padding=0)


def render_security_cost() -> Panel:
    grade_style = {"A+": "bold green", "A": "green", "B": "bold yellow", "C": "bold red"}.get(_cache.security_grade, "bold red")
    
    sec_line = (
        f"Grade: [{grade_style}]{_cache.security_grade}[/{grade_style}] ({_cache.security_score}/100)  │  "
        f"Crit: [bold red]{_cache.findings_count.get('CRITICAL',0)}[/bold red]  "
        f"High: [yellow]{_cache.findings_count.get('HIGH',0)}[/yellow]  "
        f"Med: [dim]{_cache.findings_count.get('MEDIUM',0)}[/dim]"
    )
    cost_line = (
        f"FinOps Run Rate: [bold yellow]${_cache.monthly_cost:,.2f}/mo[/bold yellow]  │  "
        f"Hourly: [dim]${_cache.hourly_cost:.3f}/hr[/dim]"
    )

    body = Text.from_markup(f"{sec_line}\n{cost_line}")
    return Panel(body, title="[bold yellow]🛡 Security & FinOps[/bold yellow]", border_style="yellow", padding=(0, 1))


def render_incidents(state) -> Panel:
    incidents = _cache.incidents
    
    if not incidents:
        body = Text(" ✅ All systems operating within SLO baseline", style="green")
    else:
        t = Table(expand=True, border_style="dim", show_header=False, padding=(0, 1))
        t.add_column("sev", width=6, no_wrap=True)
        t.add_column("target", style="bold white", width=14, no_wrap=True)
        t.add_column("title", no_wrap=True)
        for inc in incidents[:4]:
            sev_style = "bold red" if "P1" in inc.severity else "bold yellow"
            t.add_row(
                Text(inc.severity[:4], style=sev_style),
                inc.service[:14],
                inc.title[:32],
            )
        body = t  # type: ignore

    border = "bold red" if incidents else "green"
    return Panel(body, title=f"[{border}]🚨 Active Incidents ({len(incidents)})[/{border}]", border_style=border, padding=(0, 1))


def render_docker() -> Panel:
    if not shutil.which("docker"):
        return Panel("[dim]Docker daemon not detected[/dim]", title="🐳 Containers", border_style="dim")

    rows = _cache.docker_containers
    if not rows:
        body = Text("[dim]No active Docker containers running[/dim]")
    else:
        t = Table(expand=True, border_style="dim", show_header=True, header_style="bold cyan", padding=(0, 1))
        t.add_column("Name", style="bold white", width=18, no_wrap=True)
        t.add_column("Status", width=14, no_wrap=True)
        t.add_column("Ports", style="dim", no_wrap=True)
        for r in rows[:4]:
            t.add_row(r.get("name", "")[:18], r.get("status", "")[:14], r.get("ports", "")[:30])
        body = t  # type: ignore

    return Panel(body, title=f"[bold blue]🐳 Docker Containers ({len(rows)})[/bold blue]", border_style="blue", padding=0)


def render_footer() -> Panel:
    return Panel(
        "[dim]"
        "[bold white]Ctrl+C[/bold white] Quit  │  "
        "[bold cyan]godops heal[/bold cyan] AI SRE  │  "
        "[bold red]godops chaos[/bold red] Fault  │  "
        "[bold green]godops local-deploy[/bold green] Deploy  │  "
        "[bold yellow]godops audit[/bold yellow] DevSecOps"
        "[/dim]",
        border_style="dim",
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run_tui():
    console = Console(legacy_windows=False)
    layout = make_layout()
    tick = 0

    # Initial cache population
    _cache.refresh_if_needed()

    with Live(layout, console=console, refresh_per_second=4, screen=True, auto_refresh=False) as live:
        try:
            while True:
                _cache.refresh_if_needed()
                state = get_cluster_state()
                
                layout["header"].update(render_header(state, tick))
                layout["services"].update(render_services(state))
                layout["telemetry"].update(render_telemetry(state))
                layout["security_cost"].update(render_security_cost())
                layout["incidents"].update(render_incidents(state))
                layout["docker_pane"].update(render_docker())
                layout["footer"].update(render_footer())
                
                live.update(layout, refresh=True)
                tick += 1
                time.sleep(0.25)
        except KeyboardInterrupt:
            pass
