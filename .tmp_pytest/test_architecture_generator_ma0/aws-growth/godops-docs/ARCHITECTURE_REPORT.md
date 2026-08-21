# 🏛️ DevOps-God Platform Architecture & Cost Report

**Project Name:** `tagalong-aws`  
**Cloud Provider:** `AWS`  
**Architecture Tier:** `Tier 2: Growth & Balanced Mid-Scale (Recommended)`  
**Service Level Agreement (SLA):** `99.9%` | **Recovery Targets:** `RTO < 10 mins | RPO < 5 mins`  
**Estimated Monthly Spend:** **$198.00 - $257.40 USD**  
**Max Traffic Concurrency:** `5,000 - 20,000 req/sec (Auto-scales from 2 to 10 tasks)`

---

## 1. Executive Summary
Serverless Amazon ECS Fargate with ALB, Amazon DocumentDB / MongoDB Atlas, and S3 storage. Zero server patching or cluster upkeep.

**Best Suited For:** Startups with initial traction, SaaS products, and growing business platforms

---

## 2. System Topology & Architecture Diagram

```mermaid
flowchart TD
    ALB["Application Load Balancer"] --> ECS["Amazon ECS Fargate (Auto-Scale)"]
    ECS --> BE["tagalong-aws Backend Task"]
    BE --> DB[("Amazon DocumentDB / MongoDB Atlas")]
    BE --> S3[("Amazon S3")]

```

---

## 3. Bill of Materials (Detailed Monthly Cost Breakdown)

| Category | Cloud Service | Specification | Purpose | Monthly Cost |
|---|---|---|---|---|
| Edge & CDN | **Application Load Balancer + ACM** | `Multi-AZ ALB with free SSL Certificates` | Traffic distribution and health probe monitoring | **$28.00** |
| Compute | **Amazon ECS on AWS Fargate** | `2x Tasks (Serverless ECS Fargate with 1.0 vCPU, 2048MB - 4096MB RAM per instance) auto-scaling to 10 tasks` | Serverless container execution without EC2 maintenance | **$55.00** |
| Database (NoSQL) | **Amazon DocumentDB / MongoDB Atlas** | `db.t4g.medium (2 vCPU, 4GB RAM)` | Managed MongoDB storage | **$70.00** |
| Cache & Real-Time | **Amazon ElastiCache Redis** | `cache.t4g.small Single-Node` | Session state and WebSocket synchronization | **$32.00** |
| Object Storage | **Amazon S3** | `S3 Standard for uploads` | Decoupled media storage | **$8.00** |
| Registry & Secrets | **Amazon ECR + SSM Parameter Store** | `ECR Basic + SSM Parameter Store (Free)` | Container registry and secure credentials | **$5.00** |


> **Total Estimated Monthly Cloud Spend:** **$198.00 - $257.40 / month**

---

## 4. Key Tradeoffs & Architectural Characteristics

### Strengths & Advantages:
- ✅ Zero cluster management overhead — fully serverless compute
- ✅ Pre-configured for Amazon DocumentDB / MongoDB Atlas and rightsized memory allocation
- ✅ Effortless auto-scaling with predictable monthly spend

### Operational Considerations:
- ⚠️ Single-region resilience by default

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
