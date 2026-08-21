import questionary
from rich.console import Console
from core.architecture.inspector import CodebaseFingerprint
from core.architecture.tuning_state import TuningState

console = Console()

def run_network_node(state: TuningState, fp: CodebaseFingerprint) -> TuningState:
    console.print("\n[bold magenta]=== Phase 4: Network & Edge Internals ===[/bold magenta]")
    
    if fp.has_grpc or fp.has_webrtc:
        console.print("[bold yellow]⚠️ gRPC / WebRTC detected. Layer 4 NLB or specific HTTP/2 support strongly recommended.[/bold yellow]")
        
    lb_choice = questionary.select(
        "Select Load Balancer Type",
        choices=[
            questionary.Choice("Layer 7 (Application LB) - HTTP/HTTPS, path routing, WAF, SSL termination", "alb"),
            questionary.Choice("Layer 4 (Network LB) - Ultra-fast TCP/UDP, static IP, no WAF", "nlb"),
            questionary.Choice("Both (L4 in front of L7) - Static IP + WAF/SSL (Highest cost)", "both")
        ]
    ).ask()
    state.lb_type = lb_choice
    
    if state.lb_type in ["alb", "both"]:
        if fp.has_payments:
            console.print("[bold yellow]⚠️ Payment gateway (Stripe/PayPal) detected. End-to-End TLS highly recommended for PCI compliance.[/bold yellow]")
            
        ssl_choice = questionary.select(
            "Select SSL Mode",
            choices=[
                questionary.Choice("Terminate at Load Balancer (Recommended) - Easiest cert management, plain HTTP to backend", "terminate"),
                questionary.Choice("End-to-End TLS (Re-encryption) - Required for zero-trust, HIPAA, PCI-DSS", "end_to_end"),
                questionary.Choice("SSL Passthrough - LB does not decrypt, backend handles it", "passthrough")
            ]
        ).ask()
        state.ssl_mode = ssl_choice
        
        if state.ssl_mode in ["terminate", "end_to_end"]:
            cert_choice = questionary.select(
                "How do you want to manage your SSL certificate?",
                choices=[
                    questionary.Choice("Managed Certificate (Auto-renewed by cloud provider, FREE)", "managed"),
                    questionary.Choice("Let's Encrypt (cert-manager)", "lets_encrypt"),
                    questionary.Choice("Bring Your Own Certificate (Upload .pfx/.pem)", "custom")
                ]
            ).ask()
            state.ssl_cert_mode = cert_choice

        waf_choice = questionary.select(
            "Do you want to enable a Web Application Firewall (WAF)?",
            choices=[
                questionary.Choice("Yes - OWASP Core Rule Set 3.2 (SQLi, XSS protection)", "yes"),
                questionary.Choice("Yes - Custom Rules Only", "custom"),
                questionary.Choice("No - Skip WAF", "no")
            ],
            default="yes" if fp.has_payments or fp.has_auth else "no"
        ).ask()
        state.waf_enabled = waf_choice in ["yes", "custom"]
        
        if state.waf_enabled:
            waf_mode_choice = questionary.select(
                "Configure WAF Mode:",
                choices=[
                    questionary.Choice("Detection Mode (log only, no blocking)", "detection"),
                    questionary.Choice("Prevention Mode (actively blocks violating requests)", "prevention")
                ],
                default="prevention"
            ).ask()
            state.waf_mode = waf_mode_choice

    if fp.has_websockets:
        console.print("\n[bold green]✅ WebSockets detected: Auto-enabling Cookie-based Sticky Sessions on Load Balancer.[/bold green]")
        state.lb_sticky_sessions = True
    else:
        state.lb_sticky_sessions = questionary.confirm("Enable Cookie-based Sticky Sessions?", default=False).ask()
        
    ddos_choice = questionary.select(
        "Enable Advanced DDoS Protection?",
        choices=[
            questionary.Choice("Basic (Built-in, Free)", "basic"),
            questionary.Choice("Standard Network Protection (Paid ~ /mo, for enterprise)", "standard")
        ]
    ).ask()
    state.ddos_protection = ddos_choice

    return state
