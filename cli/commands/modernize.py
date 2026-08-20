"""
Command: modernize - Audit existing DevOps assets (Docker, K8s, Terraform, CI/CD) and auto-upgrade to production standards.
"""
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from core.modernizer.engine import DevOpsModernizer
from core.modernizer.agent_bridge import get_agent_bridge

console = Console()

def run_modernize(path: str = ".", apply: bool = False, agent: str = "auto"):
    console.print(f"\n[bold cyan]🔍 Scanning DevOps Assets for Modernization & Standardization:[/bold cyan] {path}\n")
    
    agent_bridge = get_agent_bridge()
    active_agents = ", ".join(agent_bridge.available_agents) if agent_bridge.available_agents else "Deterministic Fallback Engine"
    console.print(f"[dim]🤖 Active AI Modernization Engine: [bold cyan]{active_agents}[/bold cyan][/dim]\n")

    modernizer = DevOpsModernizer(root_dir=path, agent=agent)
    
    if apply:
        res = modernizer.apply_fixes()
        if res["fixes_applied"] > 0:
            console.print(Panel.fit(
                f"[bold green]✅ Applied {res['fixes_applied']} Modernization Upgrades![/bold green]\n\n"
                f"Modified Files:\n" + "\n".join(f"  • [yellow]{f}[/yellow]" for f in res["files_modified"]) + "\n\n"
                f"Infrastructure Health Score: [bold green]{res['new_health_score']}/100[/bold green] (A+)",
                title="DevOps-God Modernizer", border_style="green"
            ))
        else:
            console.print("[bold green]✨ All DevOps assets are already fully modernized and standardized![/bold green]")
        return

    # Check / Audit Mode
    report = modernizer.scan()
    
    score_style = "bold green" if report.health_score_before >= 90 else "bold yellow" if report.health_score_before >= 70 else "bold red"
    console.print(f"Standardization & Health Score: [{score_style}]{report.health_score_before}/100[/{score_style}]  │  Files Inspected: {report.total_files_inspected}\n")

    if not report.optimizations:
        console.print("[bold green]✨ Perfect Score! No security risks or optimization gaps found.[/bold green]\n")
        return

    t = Table(title=f"Detected Gaps & Modernization Upgrades ({report.optimizations_found})", border_style="blue", expand=True)
    t.add_column("Tech", style="bold cyan", width=12)
    t.add_column("Sev", width=8)
    t.add_column("File", style="yellow", width=18)
    t.add_column("Issue & Recommendation")
    t.add_column("Auto-Fix", justify="center", width=10)

    for item in report.optimizations:
        sev_style = "bold red" if item.severity in ("CRITICAL", "HIGH") else "yellow"
        t.add_row(
            item.technology,
            Text(item.severity, style=sev_style),
            item.file_path,
            f"[bold white]{item.title}[/bold white]\n[dim]{item.issue}[/dim]\n👉 [green]{item.recommendation}[/green]",
            "[bold green]YES[/bold green]" if item.auto_fix_available else "[dim]Manual[/dim]"
        )

    console.print(t)
    console.print("\n[bold yellow]💡 Tip:[/bold yellow] Run [bold cyan]godops modernize --apply[/bold cyan] to automatically apply all available upgrades with AI agent intelligence!\n")
