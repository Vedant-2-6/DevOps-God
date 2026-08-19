# 🏛️ DevOps-God System Architecture

```mermaid
graph TD
    subgraph Observability_And_Ingress ["1. Observability & Ingress"]
        K8S[Kubernetes Cluster] -->|Metrics / eBPF| Collector[Telemetry Collector]
        Collector -->|Golden Signals| SRE_Detector[Incident & Anomaly Detector]
    end

    subgraph Autonomous_AI_SRE ["2. Autonomous AI SRE Engine"]
        SRE_Detector -->|Incident Alert| AI_Diag[AI Root Cause Diagnostician]
        AI_Diag -->|Diagnostic Report| Remediator[Closed-Loop Remediation Planner]
        Remediator -->|Live Cgroups Patch| K8S
        Remediator -->|GitOps Pull Request| GitOps[GitOps Repo / ArgoCD]
        Remediator -->|Synthetic Smoke Probes| SLO_Verify[SLO Verifier]
    end

    subgraph Control_Plane ["3. Control Plane & Developer Experience"]
        CLI[godops CLI / TUI] <--> API[FastAPI Control Plane]
        WebUI[Glassmorphic Web Console] <-->|WebSockets / REST| API
        API --> Collector
        API --> SRE_Detector
        API --> Remediator
    end

    subgraph Shift_Left_Guardrails ["4. DevSecOps & FinOps"]
        IaC[Terraform / Helm Manifests] --> OPA[OPA Rego / Kyverno Policies]
        IaC --> FinOps[FinOps Cost & Rightsizing Engine]
        Container[Docker Images] --> SBOM[CycloneDX SBOM Generator]
        Container --> Trivy[Trivy Vulnerability Scanner]
    end
```

## Subsystem Breakdown

### 1. Telemetry & Golden Signals Collector (`core/telemetry/`)
- Ingests host metrics (`psutil`) and Kubernetes telemetry.
- Evaluates Google SRE 4 Golden Signals (Latency, Traffic, Errors, Saturation).
- Calculates real-time SLO error budget burn rate.

### 2. Autonomous Closed-Loop Remediation (`core/healing/`)
- **Triage:** Distinguishes between transient spikes and structural faults (OOMKilled, CrashLoopBackOff, SSL expiry).
- **RCA Engine:** Evaluates container stdout, stack traces, and correlated Git commits.
- **GitOps Reconciliation:** Generates verified Infrastructure-as-Code git diffs to prevent cluster drift.

### 3. DevSecOps & Supply Chain Security (`core/security/`)
- Static analysis on Dockerfiles, K8s manifests, and Terraform files.
- Generates CycloneDX v1.5 Software Bill of Materials (SBOM).
- Enforces OPA Rego admission policies against non-root and privileged containers.

### 4. Predictive FinOps Engine (`core/finops/`)
- Pre-deployment cloud cost calculation.
- Detection of over-provisioned memory/CPU requests and idle EBS volumes.
- Automated Spot Instance migration recommendations.
