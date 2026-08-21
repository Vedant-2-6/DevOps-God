# 🏛️ DevOps-God Platform Architecture & Cost Report

**Project Name:** `tagalong-az`  
**Cloud Provider:** `AZURE`  
**Architecture Tier:** `Tier 3: Maximum Cost-Optimized 3-Tier (Budget)`  
**Service Level Agreement (SLA):** `99.5%` | **Recovery Targets:** `RTO < 30 mins | RPO < 1 hour`  
**Estimated Monthly Spend:** **$30.00 - $37.50 USD**  
**Max Traffic Concurrency:** `500 - 3,000 req/sec (Scale-to-zero when idle)`

---

## 1. Executive Summary
Serverless Azure Container Apps (scales to 0 when idle) with Azure Static Web Apps Free tier and Azure Cosmos DB Serverless (Mongo API).

**Best Suited For:** Pre-launch MVPs, portfolio projects, and small internal line-of-business apps

---

## 2. System Topology & Architecture Diagram

```mermaid
flowchart TD
    SWA["Azure Static Web Apps (Free)"] --> ACA["Azure Container Apps (Serverless)"]
    ACA --> DB[("Azure Cosmos DB Serverless (Mongo API)")]

```

---

## 3. Bill of Materials (Detailed Monthly Cost Breakdown)

| Category | Cloud Service | Specification | Purpose | Monthly Cost |
|---|---|---|---|---|
| Frontend | **Azure Static Web Apps** | `Free Tier (100GB bandwidth, free SSL)` | Static SPA hosting | **$0.00** |
| Backend | **Azure Container Apps** | `0.25 vCPU, 2048MB (Serverless Scale-to-Zero)` | Containerized backend API execution | **$12.00** |
| Database (NoSQL) | **Azure Cosmos DB Serverless (Mongo API)** | `Pay-per-RU Serverless` | Zero idle cost MongoDB storage | **$12.00** |
| Security & Registry | **Key Vault + ACR Basic** | `Basic Tier` | Secrets and container images | **$6.00** |


> **Total Estimated Monthly Cloud Spend:** **$30.00 - $37.50 / month**

---

## 4. Key Tradeoffs & Architectural Characteristics

### Strengths & Advantages:
- ✅ Extremely economical
- ✅ Scale-to-zero keeps idle costs near zero

### Operational Considerations:
- ⚠️ Cold start latency (1-3s) after idle periods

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
