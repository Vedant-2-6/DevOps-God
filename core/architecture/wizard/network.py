from rich.prompt import Prompt, Confirm
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_network_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print("\n[bold magenta]=== Phase 4: Network & Edge Internals ===[/bold magenta]")
    
    # 1. Load Balancer Type
    console.print("What type of Load Balancer do you need?")
    console.print("  [1] Layer 7 (Application LB) - HTTP/HTTPS, path routing, WAF, SSL termination")
    console.print("  [2] Layer 4 (Network LB) - Ultra-fast TCP/UDP, static IP, no WAF")
    console.print("  [3] Both (L4 in front of L7) - Static IP + WAF/SSL (Highest cost)")
    
    if fp.has_grpc or fp.has_webrtc:
        console.print("[bold yellow]⚠️ gRPC / WebRTC detected. Layer 4 NLB or specific HTTP/2 support strongly recommended.[/bold yellow]")
        
    lb_choice = Prompt.ask("Select Load Balancer Type", choices=["1", "2", "3"], default="1")
    state.lb_type = {"1": "alb", "2": "nlb", "3": "both"}[lb_choice]
    
    # 2. SSL Offloading (Only if L7 is present)
    if state.lb_type in ["alb", "both"]:
        console.print("\nHow do you want to handle SSL/TLS encryption?")
        console.print("  [1] Terminate at Load Balancer (Recommended) - Easiest cert management, plain HTTP to backend")
        console.print("  [2] End-to-End TLS (Re-encryption) - Required for zero-trust, HIPAA, PCI-DSS")
        console.print("  [3] SSL Passthrough - LB does not decrypt, backend handles it")
        
        if fp.has_payments:
            console.print("[bold yellow]⚠️ Payment gateway (Stripe/PayPal) detected. End-to-End TLS highly recommended for PCI compliance.[/bold yellow]")
            
        ssl_choice = Prompt.ask("Select SSL Mode", choices=["1", "2", "3"], default="1")
        state.ssl_mode = {"1": "terminate", "2": "end_to_end", "3": "passthrough"}[ssl_choice]
        
        if state.ssl_mode in ["terminate", "end_to_end"]:
            console.print("\nHow do you want to manage your SSL certificate?")
            console.print("  [1] Managed Certificate (Auto-renewed by cloud provider, FREE)")
            console.print("  [2] Let's Encrypt (cert-manager)")
            console.print("  [3] Bring Your Own Certificate (Upload .pfx/.pem)")
            cert_choice = Prompt.ask("Select Certificate Mode", choices=["1", "2", "3"], default="1")
            state.ssl_cert_mode = {"1": "managed", "2": "lets_encrypt", "3": "custom"}[cert_choice]

        # 3. WAF Rules
        console.print("\nDo you want to enable a Web Application Firewall (WAF)?")
        console.print("  [1] Yes - OWASP Core Rule Set 3.2 (SQLi, XSS protection)")
        console.print("  [2] Yes - Custom Rules Only")
        console.print("  [3] No - Skip WAF")
        
        waf_choice = Prompt.ask("Enable WAF", choices=["1", "2", "3"], default="1" if fp.has_payments or fp.has_auth else "3")
        state.waf_enabled = waf_choice in ["1", "2"]
        
        if state.waf_enabled:
            console.print("\nConfigure WAF Mode:")
            console.print("  [1] Detection Mode (log only, no blocking)")
            console.print("  [2] Prevention Mode (actively blocks violating requests)")
            waf_mode_choice = Prompt.ask("Select WAF Mode", choices=["1", "2"], default="2")
            state.waf_mode = "prevention" if waf_mode_choice == "2" else "detection"

    # Sticky sessions
    if fp.has_websockets:
        console.print("\n[bold green]✅ WebSockets detected: Auto-enabling Cookie-based Sticky Sessions on Load Balancer.[/bold green]")
        state.lb_sticky_sessions = True
    else:
        state.lb_sticky_sessions = Confirm.ask("\nEnable Cookie-based Sticky Sessions?", default=False)
        
    # DDoS
    console.print("\nEnable Advanced DDoS Protection?")
    console.print("  [1] Basic (Built-in, Free)")
    console.print("  [2] Standard Network Protection (Paid ~ /mo, for enterprise)")
    ddos_choice = Prompt.ask("Select DDoS Protection", choices=["1", "2"], default="1")
    state.ddos_protection = "standard" if ddos_choice == "2" else "basic"

    return state
