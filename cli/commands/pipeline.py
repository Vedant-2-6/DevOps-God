import typer
from rich.prompt import Confirm
from core.pipeline.guided import GuidedPipeline

def run_pipeline(service: str, change: str):
    pipeline = GuidedPipeline()
    
    # We pass rich's Confirm.ask as the prompter
    def ask_human(msg: str) -> bool:
        return Confirm.ask(msg)
        
    result = pipeline.run(service, change, ask_human)
    if result.approved and result.policy_passed:
        typer.echo("Pipeline completed successfully.")
    else:
        typer.echo("Pipeline aborted or failed.")
