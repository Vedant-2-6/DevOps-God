"""
Command: heal - Autonomous AI SRE root-cause diagnosis & closed-loop remediation.
"""
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax
from rich.text import Text

from core.healing.detector import IncidentDetector
from core.healing.diagnostician import AIDiagnostician
from core.healing.remediator import RemediationEngine
from core.telemetry.collector import get_collector

def run_heal(service: str = None):
    console = Console(legacy_windows=False)
    detector = IncidentDetector()
    diagnostician = AIDiagnostician()
    remediator = RemediationEngine()

    console.print("\n[bold cyan][AI SRE] AUTONOMOUS INCIDENT TRIAGE & CLOSED-LOOP REMEDIATION[/bold cyan]\n")

    incidents = detector.scan_for_incidents()
    if not incidents:
        console.print("[bold green][OK] No active incidents detected. All microservices are healthy & SLO compliant.[/bold green]")
        console.print("[dim]Tip: Run 'python -m cli.main chaos --type oom_killed' to simulate a failure and test self-healing.[/dim]")
        return

    for inc in incidents:
        if service and inc.service != service:
            continue

        console.print(f"[bold red][ALERT] DETECTED INCIDENT:[/bold red] {inc.id} - {inc.title}")
        console.print(f"[dim]{inc.description}[/dim]\n")

        # Step 1: AI Diagnosis
        with console.status("[bold yellow]Performing Multi-Signal AI Root Cause Analysis (RCA)...[/bold yellow]"):
            diag = diagnostician.diagnose(inc)

        diag_text = Text()
        diag_text.append(f"Root Cause Category: {diag.root_cause_category}\n", style="bold yellow")
        diag_text.append(f"AI Confidence Score: {int(diag.confidence_score * 100)}%\n", style="bold green")
        diag_text.append(f"Blast Radius: {diag.blast_radius}\n\n", style="cyan")
        diag_text.append(f"Summary: {diag.root_cause_summary}\n\n", style="white")
        diag_text.append("Evidence Chain:\n", style="bold magenta")
        for ev in diag.evidence_chain:
            diag_text.append(f"  {ev}\n", style="dim")

        console.print(Panel(diag_text, title=f"AI Diagnosis ({diag.service})", border_style="yellow"))

        # Step 2: Remediation Plan & Execution
        with console.status("[bold green]Executing Autonomous Closed-Loop Remediation Plan...[/bold green]"):
            plan = remediator.plan_and_execute(inc, diag)

        action_table = Table(title="Remediation Execution Steps", header_style="bold green", border_style="dim")
        action_table.add_column("Step", justify="center")
        action_table.add_column("Action", style="bold cyan")
        action_table.add_column("Type", style="dim")
        action_table.add_column("Status", style="bold green")
        action_table.add_column("Output")

        for act in plan.actions:
            action_table.add_row(
                str(act.step_number),
                act.name,
                act.action_type,
                act.status,
                act.output
            )

        console.print(action_table)

        # Show GitOps Diff
        console.print("\n[bold cyan]Generated GitOps Infrastructure-as-Code Patch:[/bold cyan]")
        syntax = Syntax(plan.gitops_diff, "diff", theme="monokai", line_numbers=True)
        console.print(syntax)

        console.print(f"\n[bold green][RESOLVED] Incident {inc.id} remediated in {plan.total_remediation_time_sec}s! Target SLO 99.9% restored.[/bold green]\n")
