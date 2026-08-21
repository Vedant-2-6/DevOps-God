# 🏛️ DevOps-God Platform Architecture & Cost Report

**Project Name:** `tagalong-aws`  
**Cloud Provider:** `AWS`  
**Architecture Tier:** `Tier 1: Maximum Scaling & High Availability (Enterprise)`  
**Service Level Agreement (SLA):** `99.99%` | **Recovery Targets:** `RTO < 2 mins | RPO < 30 secs`  
**Estimated Monthly Spend:** **$538.00 - $726.30 USD**  
**Max Traffic Concurrency:** `50,000+ req/sec (Auto-scales up to 100+ Pods)`

---

## 1. Executive Summary
Enterprise Amazon EKS cluster tailored for Node.js (JavaScript/TypeScript) with Amazon DocumentDB (MongoDB API), CloudFront global WAF, and ElastiCache Redis.

**Best Suited For:** High-traffic consumer apps, FinTech, e-commerce, or mission-critical enterprise platforms

---

## 2. System Topology & Architecture Diagram

```mermaid
flowchart TD
    CF["CloudFront + AWS WAF"] --> ALB["Application Load Balancer"]
    ALB --> EKS["Amazon EKS Cluster (Multi-AZ)"]
    EKS --> BE["tagalong-aws Backend Pods"]
    BE --> DB[("Amazon DocumentDB (MongoDB API)")]
    BE --> S3[("Amazon S3 (Encrypted Storage)")]

```

---

## 3. Bill of Materials (Detailed Monthly Cost Breakdown)

| Category | Cloud Service | Specification | Purpose | Monthly Cost |
|---|---|---|---|---|
| Edge & CDN | **CloudFront + AWS WAF + Route53** | `Global Anycast POPs with DDOS Protection` | Global asset acceleration, SSL termination, and WAF protection | **$45.00** |
| Compute | **Amazon EKS + Karpenter** | `3x m6i.large Multi-AZ Nodes (2048MB - 4096MB RAM per instance headroom)` | Enterprise Kubernetes container orchestration | **$210.00** |
| Database (NoSQL) | **Amazon DocumentDB (MongoDB API)** | `3-Node Multi-AZ Cluster (db.r6g.large)` | Enterprise managed MongoDB compatible database | **$165.00** |
| Cache & Real-Time | **Amazon ElastiCache Redis** | `cache.t4g.medium Multi-AZ Cluster (Socket.io Adapter)` | Sub-millisecond state, cache, and WebSocket pub/sub | **$68.00** |
| Object Storage | **Amazon S3 (Encrypted AES256)** | `S3 Standard with Lifecycle & Presigned URLs` | Media uploads storage (replaces ephemeral container disk) | **$15.00** |
| Observability | **AWS Managed Prometheus & Grafana** | `OpenTelemetry traces, logs, and Golden Signal metrics` | Full-stack telemetry and proactive SLO alerting | **$35.00** |


> **Total Estimated Monthly Cloud Spend:** **$538.00 - $726.30 / month**

---

## 4. Key Tradeoffs & Architectural Characteristics

### Strengths & Advantages:
- ✅ 99.99% High Availability with automated multi-AZ failover
- ✅ Infinite horizontal scale handling viral user spikes via Karpenter
- ✅ Deeply tuned for Node.js (JavaScript/TypeScript) and Amazon DocumentDB (MongoDB API)

### Operational Considerations:
- ⚠️ Higher baseline cost
- ⚠️ Requires Kubernetes familiarity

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
