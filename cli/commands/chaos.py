"""
Command: chaos - Run Chaos Engineering fault-injection experiments.
"""
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from core.chaos.experiments import ChaosExperiment, ExperimentType
from core.chaos.runner import ChaosRunner

def run_chaos(target: str = "order-service", exp_type: str = "oom_killed"):
    console = Console(legacy_windows=False)
    runner = ChaosRunner()

    type_map = {
        "oom_killed": ExperimentType.MEMORY_OOM,
        "latency_spike": ExperimentType.LATENCY_INJECTION,
        "cpu_throttling": ExperimentType.CPU_STRESS,
        "crashloop": ExperimentType.POD_KILLER
    }

    chosen_type = type_map.get(exp_type.lower(), ExperimentType.MEMORY_OOM)

    exp = ChaosExperiment(
        id="CHAOS-EXP-01",
        name=f"Resilience Verification: {exp_type.upper()} on {target}",
        experiment_type=chosen_type,
        target_service=target,
        hypothesis=f"Cluster can self-heal within 5s when {target} suffers {exp_type} without user-facing 500 downtime."
    )

    console.print(f"\n[bold red][CHAOS] TRIGGERING FAULT INJECTION:[/bold red] {exp.name}")
    console.print(f"[dim]Hypothesis: {exp.hypothesis}[/dim]\n")

    with console.status("[bold red]Injecting fault into Kubernetes cgroups / network namespace...[/bold red]"):
        result = runner.run_experiment(exp)

    log_table = Table(title="Chaos Event Timeline", header_style="bold yellow", border_style="dim")
    log_table.add_column("Event Log", style="white")
    for log in result.log_events:
        log_table.add_row(log)
    console.print(log_table)

    res_text = Text()
    res_text.append(f"Result: {result.status} [SLO Maintained: {result.slo_maintained}]\n", style="bold green")
    res_text.append(f"Resilience Score: {result.resilience_score}/100\n", style="bold cyan")
    res_text.append(f"Mean Time to Recovery (MTTR): {result.mttr_seconds}s\n", style="bold white")
    res_text.append(f"Steady-State Restored: {result.steady_state_after}", style="dim")

    console.print(Panel(res_text, title="Chaos Verification Scorecard", border_style="green"))
    console.print("\n[bold green]Tip: Run 'python -m cli.main heal' to inspect the AI SRE closed-loop remediation report.[/bold green]\n")
