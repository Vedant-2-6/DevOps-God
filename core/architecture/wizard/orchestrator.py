from typing import Optional
import json
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm

from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

class WizardOrchestrator:
    def __init__(self, fingerprint: CodebaseFingerprint, cloud: str):
        self.fingerprint = fingerprint
        self.cloud = cloud
        self.state = TuningState()
        self.state_file = Path(".godops_state.json")

    def load_state(self):
        if self.state_file.exists():
            try:
                data = json.loads(self.state_file.read_text())
                self.state = TuningState(**data)
                return True
            except Exception:
                pass
        return False

    def save_state(self):
        self.state_file.write_text(self.state.model_dump_json(indent=2))

    def run(self) -> TuningState:
        # Ask to resume
        if self.load_state():
            resume = Confirm.ask("\n[bold green]Found a previously saved Tuning Session.[/bold green] Do you want to resume it?", default=True)
            if not resume:
                self.state = TuningState()
        
        console.print("[bold cyan]🤖 Initializing Interactive Architecture Wizard...[/bold cyan]")
        
        from core.architecture.rag_client import ask_rag_assistant
        from rich.prompt import Prompt
        want_rag = Confirm.ask("\n[bold magenta]Do you have any architecture questions before we begin? (Powered by Agentic RAG)[/bold magenta]", default=False)
        while want_rag:
            question = Prompt.ask("[cyan]Ask DevOps-God:[/cyan]")
            if question.lower() in ['exit', 'quit', 'no', 'none', 'nothing']:
                break
            console.print("[dim]Thinking...[/dim]")
            answer = ask_rag_assistant(question)
            console.print(Panel(answer, title="DevOps-God RAG Assistant", border_style="blue"))
            want_rag = Confirm.ask("\n[bold magenta]Ask another question?[/bold magenta]", default=False)
        
        from core.architecture.wizard.compute import run_compute_node
        from core.architecture.wizard.frontend import run_frontend_node
        from core.architecture.wizard.network import run_network_node
        from core.architecture.wizard.database import run_database_node
        from core.architecture.wizard.storage import run_storage_node
        from core.architecture.wizard.queue import run_queue_node
        from core.architecture.wizard.security import run_security_node
        from core.architecture.wizard.monitoring import run_monitoring_node
        
        # State Machine Pipeline
        self.state = run_compute_node(self.state, self.fingerprint)
        self.save_state()

        self.state = run_frontend_node(self.state, self.fingerprint)
        self.save_state()
        
        self.state = run_network_node(self.state, self.fingerprint)
        self.save_state()
        
        self.state = run_database_node(self.state, self.fingerprint, self.cloud)
        self.save_state()
        
        self.state = run_storage_node(self.state, self.fingerprint, self.cloud)
        self.save_state()
        
        self.state = run_queue_node(self.state, self.fingerprint, self.cloud)
        self.save_state()
        
        self.state = run_security_node(self.state, self.fingerprint)
        self.save_state()
        
        self.state = run_monitoring_node(self.state, self.fingerprint)
        self.save_state()
        
        self._show_final_review()
        
        return self.state

    def _show_final_review(self):
        console.print("\n[bold magenta]=== Phase 10: Final Review ===[/bold magenta]")
        
        summary = f"""
[bold]Cloud:[/bold] {self.cloud.upper()}
[bold]Compute:[/bold] {self.state.compute_model} ({self.state.compute_min_instances}-{self.state.compute_max_instances} replicas, {self.state.compute_scaling})
[bold]Frontend:[/bold] {self.state.frontend_hosting} (CDN: {self.state.frontend_cdn_enabled})
[bold]Load Balancer:[/bold] {self.state.lb_type} (SSL: {self.state.ssl_mode})
[bold]WAF:[/bold] {self.state.waf_mode if self.state.waf_enabled else 'Disabled'}
[bold]Database:[/bold] {self.state.db_service or 'None'} (HA: {self.state.db_ha_mode}, Private: {self.state.db_private_endpoint})
[bold]Cache:[/bold] {self.state.cache_service or 'None'} (Persistence: {self.state.cache_persistence})
[bold]Storage:[/bold] {self.state.storage_service or 'None'} (Tier: {self.state.storage_tier}, Private: {self.state.storage_network_mode == 'private_endpoint'})
[bold]Queue:[/bold] {self.state.queue_service or 'None'} (Workers: {self.state.queue_worker_scaling})
[bold]Network:[/bold] {self.state.network_topology}
[bold]Secrets:[/bold] {self.state.secrets_management}
[bold]Monitoring:[/bold] {self.state.monitoring_stack}
"""
        console.print(Panel(summary, title="DevOps-God — Final Tuning State", border_style="cyan"))
        
        if not Confirm.ask("[bold green]Confirm and generate Terraform?[/bold green]", default=True):
            console.print("[dim]Aborting generation. Your state is saved in .godops_state.json and can be resumed later.[/dim]")
            import sys
            sys.exit(0)
