"""
Command: serve - Launch the Web Control Plane and FastAPI Server.
"""
import uvicorn
from rich.console import Console

def run_serve(host: str = "127.0.0.1", port: int = 8000):
    console = Console(legacy_windows=False)
    console.print(f"\n[bold green][WebUI] LAUNCHING DEVOPS-GOD CONTROL PLANE[/bold green]")
    console.print(f"Dashboard & API running at: [bold cyan]http://{host}:{port}[/bold cyan]")
    console.print(f"OpenAPI / Swagger Docs at: [bold cyan]http://{host}:{port}/docs[/bold cyan]")
    console.print("[dim]Press Ctrl+C to stop the server.[/dim]\n")

    uvicorn.run("api.server:app", host=host, port=port, log_level="info")
