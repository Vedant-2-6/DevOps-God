<div align="center">

# ⚡ DEVOPS-GOD ⚡
### The Autonomous AI SRE & Cloud-Native Platform Engineering Control Plane

[![Kubernetes](https://img.shields.io/badge/Kubernetes-v1.30-326CE5?logo=kubernetes&logoColor=white)](https://kubernetes.io/)
[![Terraform](https://img.shields.io/badge/Terraform-v1.5+-7B42BC?logo=terraform&logoColor=white)](https://www.terraform.io/)
[![ArgoCD](https://img.shields.io/badge/ArgoCD-GitOps-EF7B4D?logo=argo&logoColor=white)](https://argo-cd.readthedocs.io/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![OPA](https://img.shields.io/badge/OPA-Policy_as_Code-4A5568?logo=openpolicyagent&logoColor=white)](https://www.openpolicyagent.org/)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

*Handle the entire cloud-native DevOps lifecycle at your fingertips: Autonomous SRE, Zero-Downtime GitOps, Shift-Left DevSecOps, FinOps Cost Optimizer, and Chaos Engineering.*

[🚀 Quickstart](#-quickstart) • [🏛️ Architecture](#-system-architecture) • [✨ Key Subsystems](#-key-subsystems) • [🎯 Interview Pitch Kit](docs/INTERVIEW_PITCH.md)

---

</div>

## 🌟 Why DevOps-God?

Traditional DevOps relies on fragmented dashboards, manual triage, and noisy 3 AM on-call paging. **DevOps-God** unites the entire lifecycle into an autonomous, closed-loop platform:

1. **🤖 Autonomous AI SRE:** Detects incidents (OOMKilled, CrashLoopBackOff, Latency Spikes), performs multi-signal Root Cause Analysis in milliseconds, applies live mitigations, and generates verified GitOps PRs to permanently eliminate configuration drift.
2. **⚡ Progressive Delivery:** 1-command canary rollouts with automated SLO rollback via ArgoCD and Flagger.
3. **🛡️ Shift-Left DevSecOps:** Built-in OPA Rego guardrails, non-root enforcement, and CycloneDX v1.5 SBOM generation.
4. **💰 Predictive FinOps:** Pre-deployment cloud cost calculation and rightsizing optimizer saving up to 40% monthly infrastructure spend.
5. **💥 Automated Chaos Gauntlet:** Built-in fault injection (pod killer, latency spikes, cgroup memory saturation) with MTTR resiliency scoring.

---

## 🏛️ System Architecture

```mermaid
graph TD
    subgraph Observability ["1. Telemetry & Observability"]
        K8S[Kubernetes Cluster] -->|Prometheus / eBPF| Collector[Telemetry Collector]
        Collector -->|Golden Signals| Detector[Incident Detector]
    end

    subgraph Autonomous_SRE ["2. Autonomous AI SRE Engine"]
        Detector -->|Alert| AI_Diag[AI Root Cause Diagnostician]
        AI_Diag -->|RCA Report| Remediator[Remediation Planner]
        Remediator -->|Live Cgroups Patch| K8S
        Remediator -->|GitOps PR| GitOps[ArgoCD / Git Repo]
    end

    subgraph Control_Plane ["3. Developer Experience"]
        CLI[godops CLI / TUI] <--> API[FastAPI Control Plane]
        WebUI[Glassmorphic Web Console] <-->|WebSockets| API
    end
```

---

## 🚀 Quickstart

### 1. Launch the Futuristic Web Control Plane
```powershell
# Windows PowerShell
.\scripts\start.ps1
```
Open **[http://localhost:8000](http://localhost:8000)** in your browser to view the real-time Glassmorphic Control Plane.

### 2. Run the Interactive Terminal UI (TUI)
```bash
python -m cli.main tui
```

### 3. Run Automated Interview Demo Script
```powershell
.\scripts\demo.ps1
```

---

## 🛠️ CLI Command Reference (`godops`)

| Command | Description |
| :--- | :--- |
| `python -m cli.main status` | View live cluster topology, Golden Signals, and host telemetry |
| `python -m cli.main audit` | Run DevSecOps security audit, OPA policy evaluation, and SBOM inspection |
| `python -m cli.main heal` | Trigger Autonomous AI SRE root-cause diagnosis & closed-loop remediation |
| `python -m cli.main chaos` | Inject Chaos Engineering faults (OOMKilled, latency spikes, crashloop) |
| `python -m cli.main cost` | Estimate cloud infrastructure costs and view FinOps rightsizing savings |
| `python -m cli.main deploy` | Execute single-command progressive canary deployment via GitOps |
| `python -m cli.main serve` | Launch the Web Control Plane Dashboard & REST/WebSocket API |

---

## 📁 Repository Structure

```
DevOps-God/
├── cli/                        # Rich & Typer CLI and Interactive TUI
│   ├── commands/               # status, audit, heal, chaos, cost, deploy, serve
│   └── tui.py                  # Full-screen terminal dashboard
├── core/                       # Core Autonomous Engines
│   ├── healing/                # AI SRE RCA & Closed-Loop Remediation
│   ├── security/               # DevSecOps, OPA Rego & SBOM Generator
│   ├── finops/                 # Cloud Cost Estimator & Rightsizer
│   ├── chaos/                  # Chaos Engineering & Resilience Evaluator
│   └── telemetry/              # eBPF / Prometheus Golden Signals Collector
├── api/                        # FastAPI REST & WebSocket Server
├── web/                        # Cyberpunk Glassmorphic Dashboard (HTML5/CSS3/JS)
├── infrastructure/             # Production Infrastructure as Code
│   ├── terraform/aws/          # Production EKS, VPC, Subnets, RDS
│   ├── terraform/local-kind/   # Local Multi-Node Kind Cluster
│   ├── k8s/helm/               # Production Microservices Helm 3 Chart
│   ├── k8s/kustomize/          # Dev / Staging / Prod Kustomize Overlays
│   ├── k8s/argocd/             # GitOps Application & ApplicationSets
│   ├── k8s/monitoring/         # Prometheus Alert Rules & OpenTelemetry
│   └── policies/opa/           # OPA Rego Admission Policies
├── services/                   # Reference Polyglot Microservices
│   ├── order-service/          # FastAPI service + Hardened Dockerfile
│   ├── payment-service/        # Node.js Express service + Dockerfile
│   └── notification-service/   # Async worker + Dockerfile
├── docs/                       # Recruiter & Interview Kit
│   ├── INTERVIEW_PITCH.md      # Word-for-word recruiter talking points
│   ├── ARCHITECTURE.md         # Deep architectural design
│   └── RUNBOOK.md              # SRE production incident runbook
└── scripts/                    # Automation & demo scripts (PowerShell)
```

---

## 🎯 Recruiter & Interview Pitch Kit
Looking to ace a Platform Engineering or Senior SRE interview? Check out the **[Interview Pitch Guide](docs/INTERVIEW_PITCH.md)** containing:
- 60-second elevator pitch
- Deep-dive technical Q&A (closed-loop remediation, safety guardrails, FinOps)
- MTTR and resilience metrics
