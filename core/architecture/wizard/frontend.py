from rich.prompt import Prompt, Confirm
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_frontend_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print("\n[bold magenta]=== Phase 3: Frontend Hosting ===[/bold magenta]")
    
    # Simple heuristic to determine if frontend is detected in the services
    has_frontend = any("react" in s.framework.lower() or "next" in s.framework.lower() or "vue" in s.framework.lower() or "angular" in s.framework.lower() for s in fp.services)
    
    # Check package.json explicitly if we missed it
    if not has_frontend:
        # Just ask the user if they have a frontend
        has_frontend = Confirm.ask("Does your architecture include a standalone Frontend (React, Vue, Angular, Next.js)?", default=True)
    
    if not has_frontend:
        state.frontend_hosting = "none"
        console.print("[dim]Skipping Frontend Hosting configuration.[/dim]")
        return state

    if fp.has_ssr_frontend:
        console.print("[bold yellow]⚠️ Server-Side Rendered (SSR) frontend detected (Next.js/Nuxt).[/bold yellow]")
        console.print("Static hosting (S3/Storage) is NOT compatible. Restricting to serverful environments.")
        
        console.print("  [1] Container App (Frontend) - Same infra as backend, scale-to-zero")
        console.print("  [2] App Service (Frontend) - Full SSR support, always-on")
        console.print("  [3] Front Door Edge (Standalone CDN + Server) - Enterprise routing")
        
        choice = Prompt.ask("Select Frontend Hosting", choices=["1", "2", "3"], default="1")
        state.frontend_hosting = {"1": "container_app", "2": "app_service", "3": "front_door"}[choice]
    else:
        console.print("Where do you want to HOST the frontend?")
        console.print("  [1] Static Web Apps (SWA) - Built-in CI/CD, free tier, global edge")
        console.print("  [2] Object Storage + CDN - Ultra-cheap (/mo), highly scalable")
        console.print("  [3] Container App (Frontend) - Unified infrastructure with backend")
        console.print("  [4] App Service (Frontend) - Traditional persistent web server")
        
        choice = Prompt.ask("Select Frontend Hosting", choices=["1", "2", "3", "4"], default="1")
        state.frontend_hosting = {"1": "swa", "2": "storage_cdn", "3": "container_app", "4": "app_service"}[choice]
        
    state.frontend_cdn_enabled = Confirm.ask("Enable Global CDN for frontend assets?", default=True)
    
    return state
