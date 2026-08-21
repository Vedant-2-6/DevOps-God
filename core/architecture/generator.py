"""
Architecture Generator: Materializes the approved architecture into Modular Terraform,
CNCF-standard Kubernetes manifests, Prometheus/Grafana Golden Signals, and stores a comprehensive
Architecture Report in `godops-docs/ARCHITECTURE_REPORT.md`.
"""
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import json

from core.architecture.models import ArchitectureOption, ArchitectureReport
from core.architecture.tuning_state import TuningState


class ArchitectureGenerator:
    def generate(
        self,
        root_dir: str,
        option: ArchitectureOption,
        project_name: str,
        tuning_state: Optional[TuningState] = None
    ) -> ArchitectureReport:
        root = Path(root_dir).resolve()
        name = project_name.lower().replace(" ", "-")
        root.mkdir(parents=True, exist_ok=True)
        files_created = []

        # 1. Generate Docs Directory & Architecture Report (godops-docs/)
        docs_dir = root / "godops-docs"
        docs_dir.mkdir(parents=True, exist_ok=True)
        report_path = docs_dir / "ARCHITECTURE_REPORT.md"
        report_content = self._build_markdown_report(project_name, option)
        report_path.write_text(report_content, encoding="utf-8")
        files_created.append(str(report_path.relative_to(root)))

        # 2. Generate CNCF-Standard Kubernetes Manifests
        k8s_dir = root / "k8s"
        k8s_dir.mkdir(parents=True, exist_ok=True)
        files_created.extend(self._generate_cncf_k8s(k8s_dir, project_name, option))

        # 3. Generate CNCF-Standard Observability (Grafana Golden Signals + Prometheus Alerts)
        obs_dir = root / "observability"
        obs_dir.mkdir(parents=True, exist_ok=True)
        files_created.extend(self._generate_cncf_observability(obs_dir, project_name, option))

        # 4. Generate Modular Terraform
        tf_dir = root / "terraform"
        tf_dir.mkdir(parents=True, exist_ok=True)
        files_created.extend(self._generate_modular_terraform(tf_dir, project_name, option, tuning_state))

        return ArchitectureReport(
            project_name=project_name,
            cloud_provider=option.cloud_provider.upper(),
            selected_tier=option.title,
            total_monthly_cost=option.estimated_monthly_cost_min,
            sla=option.sla,
            files_generated=files_created,
            report_file_path=str(report_path)
        )

    # -------------------------------------------------------------------------
    # Comprehensive Markdown Report Generator (godops-docs/)
    # -------------------------------------------------------------------------
    def _build_markdown_report(self, name: str, opt: ArchitectureOption) -> str:
        services_table = "| Category | Cloud Service | Specification | Purpose | Monthly Cost |\n|---|---|---|---|---|\n"
        for s in opt.services:
            services_table += f"| {s.category} | **{s.service_name}** | `{s.tier_spec}` | {s.purpose} | **${s.monthly_cost_usd:.2f}** |\n"

        pros_list = "\n".join(f"- ✅ {p}" for p in opt.pros)
        cons_list = "\n".join(f"- ⚠️ {c}" for c in opt.cons)

        return f"""# 🏛️ DevOps-God Platform Architecture & Cost Report

**Project Name:** `{name}`  
**Cloud Provider:** `{opt.cloud_provider.upper()}`  
**Architecture Tier:** `{opt.title}`  
**Service Level Agreement (SLA):** `{opt.sla}` | **Recovery Targets:** `{opt.rto_rpo}`  
**Estimated Monthly Spend:** **${opt.estimated_monthly_cost_min:.2f} - ${opt.estimated_monthly_cost_max:.2f} USD**  
**Max Traffic Concurrency:** `{opt.max_concurrent_users}`

---

## 1. Executive Summary
{opt.summary}

**Best Suited For:** {opt.best_for}

---

## 2. System Topology & Architecture Diagram

```mermaid
{opt.mermaid_diagram}
```

---

## 3. Bill of Materials (Detailed Monthly Cost Breakdown)

{services_table}

> **Total Estimated Monthly Cloud Spend:** **${opt.estimated_monthly_cost_min:.2f} - ${opt.estimated_monthly_cost_max:.2f} / month**

---

## 4. Key Tradeoffs & Architectural Characteristics

### Strengths & Advantages:
{pros_list}

### Operational Considerations:
{cons_list}

---

## 5. Standard Practices & Security Compliance Checklist

- [x] **Zero-Trust Non-Root Execution:** All containers run under non-root users (`USER node` / `USER nobody`).
- [x] **Zero-Secret Codebase:** All sensitive tokens wired via Managed Identity / Key Vault / Secrets Manager (`secrets.auto.tfvars`).
- [x] **CNCF Reliability Guardrails:** Kubernetes manifests include PodDisruptionBudgets (`PDB`) and NetworkPolicies.
- [x] **Golden Signals Monitoring:** OpenTelemetry metrics & Grafana dashboards tracking Latency, Traffic, Errors, and Saturation.
- [x] **Automated Cost Control:** Auto-scaling configured with strict min/max replica boundaries to prevent runaway cloud bills.

---

## 6. Next Steps & Deployment Runbook

1. **Verify Terraform Plan:**
   ```bash
   cd terraform/env/dev
   terraform init
   terraform plan
   ```
2. **Deploy Kubernetes Manifests:**
   ```bash
   kubectl apply -f k8s/
   ```
3. **Import Grafana Golden Signals Dashboard:**
   Import `observability/grafana-dashboard.json` into your Grafana instance.
"""

    # -------------------------------------------------------------------------
    # CNCF Best Practice Kubernetes Generator
    # -------------------------------------------------------------------------
    def _generate_cncf_k8s(self, k8s_dir: Path, name: str, opt: ArchitectureOption) -> List[str]:
        files = []

        # 1. Namespace
        ns_file = k8s_dir / "namespace.yaml"
        if not ns_file.exists():
            ns_file.write_text(f"""apiVersion: v1
kind: Namespace
metadata:
  name: {name}
  labels:
    name: {name}
    managed-by: devops-god
""", encoding="utf-8")
            files.append(str(ns_file.name))

        # 2. Backend Deployment with CNCF Best Practices
        dep_file = k8s_dir / "backend-deployment.yaml"
        if not dep_file.exists():
            dep_file.write_text(f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}-backend
  namespace: {name}
  labels:
    app.kubernetes.io/name: {name}-backend
    app.kubernetes.io/part-of: {name}
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: {name}-backend
  template:
    metadata:
      labels:
        app: {name}-backend
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        fsGroup: 10001
      containers:
      - name: backend
        image: {name}-backend:latest
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 5000
          name: http
        resources:
          limits:
            cpu: "500m"
            memory: "512Mi"
          requests:
            cpu: "100m"
            memory: "256Mi"
        startupProbe:
          httpGet:
            path: /api/health
            port: 5000
          failureThreshold: 30
          periodSeconds: 5
        livenessProbe:
          httpGet:
            path: /api/health
            port: 5000
          initialDelaySeconds: 10
          periodSeconds: 15
        readinessProbe:
          httpGet:
            path: /api/health
            port: 5000
          initialDelaySeconds: 5
          periodSeconds: 5
""", encoding="utf-8")
            files.append(str(dep_file.name))

        # 3. PodDisruptionBudget (Zero-Downtime Node Upgrades)
        pdb_file = k8s_dir / "pdb.yaml"
        if not pdb_file.exists():
            pdb_file.write_text(f"""apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: {name}-backend-pdb
  namespace: {name}
spec:
  minAvailable: 1
  selector:
    matchLabels:
      app: {name}-backend
""", encoding="utf-8")
            files.append(str(pdb_file.name))

        # 4. NetworkPolicy (Zero-Trust East-West Traffic)
        np_file = k8s_dir / "network-policy.yaml"
        if not np_file.exists():
            np_file.write_text(f"""apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: {name}-default-deny-ingress
  namespace: {name}
spec:
  podSelector: {{}}
  policyTypes:
  - Ingress
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: {name}-allow-backend-from-ingress
  namespace: {name}
spec:
  podSelector:
    matchLabels:
      app: {name}-backend
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: ingress-nginx
    ports:
    - protocol: TCP
      port: 5000
""", encoding="utf-8")
            files.append(str(np_file.name))

        # 5. HPA v2
        hpa_file = k8s_dir / "hpa.yaml"
        if not hpa_file.exists():
            hpa_file.write_text(f"""apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {name}-backend-hpa
  namespace: {name}
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {name}-backend
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 80
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
""", encoding="utf-8")
            files.append(str(hpa_file.name))

        return files

    # -------------------------------------------------------------------------
    # CNCF Best Practice Observability & Alerts Generator
    # -------------------------------------------------------------------------
    def _generate_cncf_observability(self, obs_dir: Path, name: str, opt: ArchitectureOption) -> List[str]:
        files = []

        # 1. Prometheus Alerting Rules
        alerts_file = obs_dir / "prometheus-alerts.yaml"
        if not alerts_file.exists():
            alerts_file.write_text(f"""apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: {name}-golden-signals-alerts
  labels:
    role: alert-rules
spec:
  groups:
  - name: {name}-sre-alerts
    rules:
    - alert: HighHttpErrorRate
      expr: (sum(rate(http_requests_total{{status=~"5.."}}[5m])) / sum(rate(http_requests_total[5m]))) * 100 > 2
      for: 2m
      labels:
        severity: critical
      annotations:
        summary: "HTTP 5xx Error Rate > 2% on {name}"
        description: "Application is breaching its SLO. Rate of 5xx errors is currently {{ $value }}%."

    - alert: HighP99Latency
      expr: histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket[5m])) by (le)) > 0.5
      for: 3m
      labels:
        severity: warning
      annotations:
        summary: "P99 Latency > 500ms on {name}"
        description: "P99 latency has exceeded 500ms for 3 consecutive minutes."

    - alert: PodCrashLoopBackOff
      expr: rate(kube_pod_container_status_restarts_total{{namespace="{name}"}}[5m]) * 60 > 2
      for: 1m
      labels:
        severity: critical
      annotations:
        summary: "Container crashloop detected in namespace {name}"
""", encoding="utf-8")
            files.append(str(alerts_file.name))

        # 2. Grafana Golden Signals Dashboard JSON
        dash_file = obs_dir / "grafana-golden-signals.json"
        if not dash_file.exists():
            dash_json = {
                "title": f"{name.upper()} - SRE Golden Signals (RED & USE)",
                "timezone": "browser",
                "schemaVersion": 36,
                "panels": [
                    {"title": "Request Rate (RPS)", "type": "timeseries", "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0}},
                    {"title": "HTTP Error Rate (%)", "type": "timeseries", "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0}},
                    {"title": "Latency Distribution (P50, P90, P99)", "type": "timeseries", "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8}},
                    {"title": "Container CPU & Memory Saturation", "type": "timeseries", "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8}}
                ]
            }
            dash_file.write_text(json.dumps(dash_json, indent=2), encoding="utf-8")
            files.append(str(dash_file.name))

        return files

    # -------------------------------------------------------------------------
    # Cloud-Specific Modular Terraform Generator (Real-World Enterprise Modules)
    # -------------------------------------------------------------------------
    def _generate_modular_terraform(self, tf_dir: Path, name: str, opt: ArchitectureOption, tuning_state: Optional[TuningState] = None) -> List[str]:
        files = []
        cloud = opt.cloud_provider.lower()
        tier = opt.tier_name.lower()

        # Detect DB type from architecture option services
        db_type = "mongodb" if any("mongo" in s.service_name.lower() or "docdb" in s.service_name.lower() or "cosmos" in s.service_name.lower() for s in opt.services) else "postgresql"

        template_data = None
        if cloud == "azure":
            from core.architecture.cloud_templates import get_azure_templates
            template_data = get_azure_templates(name, tier, db_type, tuning_state)
        elif cloud == "aws":
            from core.architecture.cloud_templates import get_aws_templates
            template_data = get_aws_templates(name, tier, db_type, tuning_state)

        if template_data:
            modules_dir = tf_dir / "modules"
            env_dir = tf_dir / "env"

            # Write reusable modules
            for mod_name, files_dict in template_data.get("modules", {}).items():
                mod_path = modules_dir / mod_name
                mod_path.mkdir(parents=True, exist_ok=True)
                for fname, fcontent in files_dict.items():
                    dest = mod_path / fname
                    if not dest.exists():
                        dest.write_text(fcontent, encoding="utf-8")
                        files.append(f"terraform/modules/{mod_name}/{fname}")

            # Write environment configurations (dev, uat, prod)
            for env_name, env_files in template_data.get("envs", {}).items():
                e_path = env_dir / env_name
                e_path.mkdir(parents=True, exist_ok=True)
                for fname, fcontent in env_files.items():
                    dest = e_path / fname
                    if not dest.exists():
                        dest.write_text(fcontent, encoding="utf-8")
                        files.append(f"terraform/env/{env_name}/{fname}")

        return files
