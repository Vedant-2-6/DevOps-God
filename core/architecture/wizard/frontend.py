import questionary
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_frontend_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print("\n[bold magenta]=== Phase 3: Frontend Hosting ===[/bold magenta]")
    
    has_frontend = any("react" in s.framework.lower() or "next" in s.framework.lower() or "vue" in s.framework.lower() or "angular" in s.framework.lower() for s in fp.services)
    
    if not has_frontend:
        has_frontend = questionary.confirm("Does your architecture include a standalone Frontend (React, Vue, Angular, Next.js)?", default=True).ask()
    
    if not has_frontend:
        state.frontend_hosting = "none"
        console.print("[dim]Skipping Frontend Hosting configuration.[/dim]")
        return state

    if fp.has_ssr_frontend:
        console.print("[bold yellow]⚠️ Server-Side Rendered (SSR) frontend detected (Next.js/Nuxt).[/bold yellow]")
        console.print("Static hosting (S3/Storage) is NOT compatible. Restricting to serverful environments.")
        
        choice = questionary.select(
            "Select Frontend Hosting",
            choices=[
                questionary.Choice("Container App (Frontend) - Same infra as backend, scale-to-zero", "container_app"),
                questionary.Choice("App Service (Frontend) - Full SSR support, always-on", "app_service"),
                questionary.Choice("Front Door Edge (Standalone CDN + Server) - Enterprise routing", "front_door")
            ]
        ).ask()
        state.frontend_hosting = choice
    else:
        choice = questionary.select(
            "Where do you want to HOST the frontend?",
            choices=[
                questionary.Choice("Static Web Apps (SWA) - Built-in CI/CD, free tier, global edge", "swa"),
                questionary.Choice("Object Storage + CDN - Ultra-cheap (/mo), highly scalable", "storage_cdn"),
                questionary.Choice("Container App (Frontend) - Unified infrastructure with backend", "container_app"),
                questionary.Choice("App Service (Frontend) - Traditional persistent web server", "app_service")
            ]
        ).ask()
        state.frontend_hosting = choice
        
    state.frontend_cdn_enabled = questionary.confirm("Enable Global CDN for frontend assets?", default=True).ask()
    
    return state
