# 🏛️ DevOps-God Platform Architecture & Cost Report

**Project Name:** `tagalong-az`  
**Cloud Provider:** `AZURE`  
**Architecture Tier:** `Tier 1: Maximum Scaling & High Availability (Enterprise)`  
**Service Level Agreement (SLA):** `99.99%` | **Recovery Targets:** `RTO < 2 mins | RPO < 30 secs`  
**Estimated Monthly Spend:** **$527.00 - $711.45 USD**  
**Max Traffic Concurrency:** `50,000+ req/sec (Auto-scales up to 100+ Pods)`

---

## 1. Executive Summary
Enterprise Azure Kubernetes Service (AKS) configured for Node.js (JavaScript/TypeScript) with Azure Cosmos DB (MongoDB vCore), Front Door WAF, and Key Vault Managed Identities.

**Best Suited For:** Enterprise Azure ecosystems, compliance-heavy banking, and global scale apps

---

## 2. System Topology & Architecture Diagram

```mermaid
flowchart TD
    AFD["Azure Front Door + WAF"] --> AKS["Azure Kubernetes Service (AKS)"]
    AKS --> BE["tagalong-az Backend Pods"]
    BE --> DB[("Azure Cosmos DB (MongoDB vCore)")]
    BE --> KV["Azure Key Vault (RBAC)"]
    BE --> ST["Azure Blob Storage"]

```

---

## 3. Bill of Materials (Detailed Monthly Cost Breakdown)

| Category | Cloud Service | Specification | Purpose | Monthly Cost |
|---|---|---|---|---|
| Edge & CDN | **Azure Front Door + WAF** | `Global Anycast CDN with Managed Ruleset` | SSL offloading and Layer 7 protection | **$45.00** |
| Compute | **Azure Kubernetes Service (AKS)** | `3x Standard_D4s_v5 Nodes (Zone-Redundant)` | Enterprise container microservices orchestration | **$195.00** |
| Database (NoSQL) | **Azure Cosmos DB (MongoDB vCore)** | `M30 (4 vCPU, 16GB RAM) High Availability` | Dedicated MongoDB API cluster with 99.99% SLA | **$175.00** |
| Cache & Real-Time | **Azure Cache for Redis** | `Standard C2 (2.5GB) Multi-AZ` | Distributed session caching & WebSocket adapter | **$75.00** |
| Storage | **Azure Blob Storage** | `Hot Tier with CORS & SAS Tokens` | Decoupled media uploads | **$12.00** |
| Security & Registry | **Azure Key Vault + ACR Premium** | `RBAC KeyVault + Geo-Replicated ACR` | Secrets management & container images | **$25.00** |


> **Total Estimated Monthly Cloud Spend:** **$527.00 - $711.45 / month**

---

## 4. Key Tradeoffs & Architectural Characteristics

### Strengths & Advantages:
- ✅ 99.99% Availability with Zone-Redundant compute and data
- ✅ Native alignment with Azure Cosmos DB (MongoDB vCore)
- ✅ Seamless integration with Key Vault Managed Identities

### Operational Considerations:
- ⚠️ Higher baseline spend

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
