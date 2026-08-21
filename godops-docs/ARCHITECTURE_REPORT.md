# 🏛️ DevOps-God Platform Architecture & Cost Report

**Project Name:** `DevOps-God`  
**Cloud Provider:** `AZURE`  
**Architecture Tier:** `Tier 2: Growth & Balanced Mid-Scale (Discova Pattern)`  
**Service Level Agreement (SLA):** `99.9%` | **Recovery Targets:** `RTO < 10 mins | RPO < 5 mins`  
**Estimated Monthly Spend:** **$180.00 - $234.00 USD**  
**Max Traffic Concurrency:** `5,000 - 20,000 req/sec (Auto-scales from 2 to 10 instances)`

---

## 1. Executive Summary
The battle-tested Discova architecture: Azure Linux App Service, Azure Static Web Apps, Azure Cosmos DB (MongoDB vCore), and Key Vault.

**Best Suited For:** Startups, scale-ups, and modern web platforms seeking enterprise-grade stability

---

## 2. System Topology & Architecture Diagram

```mermaid
flowchart TD
    SWA["Azure Static Web Apps"] --> AS["Azure App Service (DevOps-God)"]
    AS --> DB[("Azure Cosmos DB (MongoDB vCore)")]
    AS --> KV["Azure Key Vault"]
    AS --> ST["Azure Blob Storage"]

```

---

## 3. Bill of Materials (Detailed Monthly Cost Breakdown)

| Category | Cloud Service | Specification | Purpose | Monthly Cost |
|---|---|---|---|---|
| Frontend Hosting | **Azure Static Web Apps** | `Standard Tier with Global Edge CDN` | Fast React/Vue frontend SPA hosting | **$9.00** |
| Backend Compute | **Azure Linux App Service Plan** | `P1v2 / B1 (Auto-scale 2-10 instances)` | Managed container execution with health probes | **$60.00** |
| Database (NoSQL) | **Azure Cosmos DB (MongoDB vCore)** | `M10 (1 vCPU, 4GB RAM) / MongoDB Atlas` | Managed MongoDB compatible database | **$65.00** |
| Cache & Real-Time | **Azure Cache for Redis** | `Basic C1 (1GB)` | WebSocket synchronization and caching | **$28.00** |
| Storage | **Azure Blob Storage** | `Storage Account Standard` | Decoupled file storage | **$6.00** |
| Security & Registry | **Azure Key Vault + ACR** | `Standard KeyVault + Basic ACR` | Zero-secret codebase architecture | **$12.00** |


> **Total Estimated Monthly Cloud Spend:** **$180.00 - $234.00 / month**

---

## 4. Key Tradeoffs & Architectural Characteristics

### Strengths & Advantages:
- ✅ Proven Discova standard: zero server maintenance and clean separation of frontend & backend
- ✅ Tailored data layer: Azure Cosmos DB (MongoDB vCore)
- ✅ Strict security with Key Vault secrets and Managed Identities

### Operational Considerations:
- ⚠️ App Service plan scaling has a 30s warmup period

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
