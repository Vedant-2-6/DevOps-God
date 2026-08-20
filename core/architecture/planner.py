"""
Architecture Planner: Generates 3 well-defined cloud architectural tiers
(Enterprise HA, Growth Mid-Scale, Budget Cost-Optimized) across AWS, Azure, GCP, OCI, and Kubernetes.
"""
from typing import Dict, Any, List
from core.architecture.models import ArchitectureOption, CloudServiceItem, ArchitecturePlan


class ArchitecturePlanner:
    def plan(self, project_name: str, cloud_provider: str = "aws", detected_frameworks: Dict[str, str] = None) -> ArchitecturePlan:
        cloud = cloud_provider.lower().strip()
        if cloud not in ["aws", "azure", "gcp", "oci", "k8s"]:
            cloud = "aws"

        detected_frameworks = detected_frameworks or {"backend": "Node.js", "frontend": "React"}

        options = {}
        if cloud == "aws":
            options = self._build_aws_options(project_name)
        elif cloud == "azure":
            options = self._build_azure_options(project_name)
        elif cloud == "gcp":
            options = self._build_gcp_options(project_name)
        elif cloud == "oci":
            options = self._build_oci_options(project_name)
        elif cloud == "k8s":
            options = self._build_k8s_options(project_name)

        return ArchitecturePlan(
            project_name=project_name,
            detected_frameworks=detected_frameworks,
            options=options,
            recommended_tier="growth"
        )

    # -------------------------------------------------------------------------
    # AWS Architecture Options
    # -------------------------------------------------------------------------
    def _build_aws_options(self, name: str) -> Dict[str, ArchitectureOption]:
        return {
            "enterprise": ArchitectureOption(
                cloud_provider="aws",
                tier_name="enterprise",
                title="Tier 1: Maximum Scaling & High Availability (Enterprise)",
                badge="🛡️ 99.99% SLA • Multi-AZ Cluster • Auto-Healing • Zero-Downtime",
                estimated_monthly_cost_min=420.0,
                estimated_monthly_cost_max=680.0,
                max_concurrent_users="50,000+ req/sec (Auto-scales up to 100+ Pods)",
                sla="99.99%",
                rto_rpo="RTO < 2 mins | RPO < 30 secs",
                summary="Production-grade Amazon EKS cluster with Karpenter autoscaling, Multi-AZ Aurora PostgreSQL database, CloudFront global CDN with WAF, and ElastiCache Redis.",
                services=[
                    CloudServiceItem(category="Edge & CDN", service_name="CloudFront + AWS WAF + Route53", tier_spec="Global Edge POPs with DDOS Protection", purpose="Global asset acceleration, SSL termination, and SQLi/XSS blocking", monthly_cost_usd=45.0),
                    CloudServiceItem(category="Compute", service_name="Amazon EKS + Karpenter", tier_spec="3x m6i.large Multi-AZ Nodes (Auto-scales to 20 nodes)", purpose="Enterprise Kubernetes container orchestration", monthly_cost_usd=210.0),
                    CloudServiceItem(category="Database", service_name="Amazon Aurora Serverless v2 PostgreSQL", tier_spec="0.5 - 16 ACUs with Multi-AZ Replication", purpose="Highly available ACID relational database with instant failover", monthly_cost_usd=135.0),
                    CloudServiceItem(category="Cache", service_name="Amazon ElastiCache Redis", tier_spec="cache.t4g.medium Multi-AZ Cluster", purpose="Sub-millisecond session state and database query caching", monthly_cost_usd=68.0),
                    CloudServiceItem(category="Storage & Registry", service_name="Amazon S3 + ECR", tier_spec="Encrypted S3 Bucket (AES256) + Immutable ECR", purpose="Application uploads and Docker container image repository", monthly_cost_usd=22.0),
                    CloudServiceItem(category="Observability", service_name="AWS Managed Prometheus & Grafana", tier_spec="OpenTelemetry traces, logs, and Golden Signal metrics", purpose="Full-stack telemetry and proactive SLO alerting", monthly_cost_usd=35.0),
                ],
                mermaid_diagram=f"""flowchart TD
    subgraph Edge ["🌍 Global Edge & Security"]
        CF["CloudFront CDN + AWS WAF"] --> ALB["Application Load Balancer"]
    end
    subgraph EKS ["☸️ Amazon EKS Cluster (Multi-AZ)"]
        ALB --> ING["Nginx Ingress Controller"]
        ING --> FE["Frontend SPA Pods (Replicas: 3-20)"]
        ING --> BE["Backend API Pods (Replicas: 3-50)"]
    end
    subgraph Data ["💾 Managed Enterprise Data Tier"]
        BE --> REDIS[("ElastiCache Redis Multi-AZ")]
        BE --> AURORA[("Aurora PostgreSQL Multi-AZ")]
        BE --> S3[("Amazon S3 (Encrypted Storage)")]
    end
""",
                pros=[
                    "Highest availability (99.99%) with automated multi-AZ failover",
                    "Infinite horizontal scale handling viral user spikes via Karpenter",
                    "Military-grade security with AWS WAF, KMS encryption, and IAM OIDC roles"
                ],
                cons=[
                    "Higher baseline cost (~$420-$680/mo)",
                    "Requires Kubernetes cluster management familiarity"
                ],
                best_for="High-traffic consumer apps, FinTech, e-commerce, or mission-critical enterprise platforms"
            ),
            "growth": ArchitectureOption(
                cloud_provider="aws",
                tier_name="growth",
                title="Tier 2: Growth & Balanced Mid-Scale (Recommended)",
                badge="⚡ 99.9% SLA • Serverless ECS Fargate • Managed RDS • Cost-Efficient",
                estimated_monthly_cost_min=120.0,
                estimated_monthly_cost_max=220.0,
                max_concurrent_users="5,000 - 20,000 req/sec (Auto-scales from 2 to 10 tasks)",
                sla="99.9%",
                rto_rpo="RTO < 10 mins | RPO < 5 mins",
                summary="Serverless Amazon ECS on AWS Fargate with Application Load Balancer, managed RDS PostgreSQL, and S3 storage. Zero server maintenance.",
                services=[
                    CloudServiceItem(category="Edge & CDN", service_name="Application Load Balancer + ACM", tier_spec="Multi-AZ ALB with free SSL Certificates", purpose="Traffic distribution and health probe monitoring", monthly_cost_usd=28.0),
                    CloudServiceItem(category="Compute", service_name="Amazon ECS on AWS Fargate", tier_spec="2x Tasks (1 vCPU, 2GB RAM) auto-scaling to 10 tasks", purpose="Serverless container execution without EC2 maintenance", monthly_cost_usd=55.0),
                    CloudServiceItem(category="Database", service_name="Amazon RDS PostgreSQL", tier_spec="db.t4g.medium (2 vCPU, 4GB RAM) with Automated Backups", purpose="Managed reliable relational database storage", monthly_cost_usd=58.0),
                    CloudServiceItem(category="Storage & Registry", service_name="Amazon S3 + ECR", tier_spec="S3 Standard + ECR Basic", purpose="Static asset hosting, uploads, and image repository", monthly_cost_usd=12.0),
                ],
                mermaid_diagram=f"""flowchart TD
    subgraph Traffic ["🌐 Public Traffic"]
        USER["Users"] --> ALB["Application Load Balancer"]
    end
    subgraph Compute ["🚀 Serverless ECS Fargate"]
        ALB --> FE["Frontend Task (1-5 instances)"]
        ALB --> BE["Backend API Task (2-10 instances)"]
    end
    subgraph Storage ["📦 Managed Data Tier"]
        BE --> RDS[("Amazon RDS PostgreSQL db.t4g.medium")]
        BE --> S3[("Amazon S3 Bucket")]
    end
""",
                pros=[
                    "Zero cluster overhead — fully managed serverless compute",
                    "Effortless scaling with predictable mid-market monthly spend (~$120-$220/mo)",
                    "Simple disaster recovery with automated daily RDS snapshots"
                ],
                cons=[
                    "Single-region resilience (can be upgraded to multi-region later)",
                    "Slight cold-start on heavy scale-out events"
                ],
                best_for="Startups with initial traction, SaaS products, and growing business platforms"
            ),
            "budget": ArchitectureOption(
                cloud_provider="aws",
                tier_name="budget",
                title="Tier 3: Maximum Cost-Optimized 3-Tier (Budget)",
                badge="💰 99.5% SLA • AWS App Runner / Fargate • Micro DB • Ultra-Low Cost",
                estimated_monthly_cost_min=28.0,
                estimated_monthly_cost_max=55.0,
                max_concurrent_users="500 - 3,000 req/sec (Scales on demand)",
                sla="99.5%",
                rto_rpo="RTO < 30 mins | RPO < 1 hour",
                summary="Ultra lean setup using AWS App Runner / Lightweight ECS Fargate with Burstable RDS db.t4g.micro and free-tier SSM parameter store for secrets.",
                services=[
                    CloudServiceItem(category="Compute", service_name="AWS App Runner / ECS Fargate Spot", tier_spec="0.25 vCPU, 0.5GB RAM (Scale-to-min on idle)", purpose="Lightweight serverless container hosting", monthly_cost_usd=15.0),
                    CloudServiceItem(category="Database", service_name="Amazon RDS PostgreSQL", tier_spec="db.t4g.micro (Single-AZ)", purpose="Low-cost relational storage for early development", monthly_cost_usd=18.0),
                    CloudServiceItem(category="Storage & Registry", service_name="Amazon S3 + SSM", tier_spec="S3 Standard + SSM Parameter Store (Free)", purpose="Uploads and encrypted configuration secrets", monthly_cost_usd=4.0),
                ],
                mermaid_diagram=f"""flowchart TD
    USER["Users"] --> AR["AWS App Runner (Auto-HTTPS)"]
    AR --> BE["Backend App Container"]
    BE --> RDS[("Amazon RDS db.t4g.micro")]
    BE --> S3[("Amazon S3")]
""",
                pros=[
                    "Lowest possible monthly cost ($28 - $55/mo)",
                    "Zero infrastructure operational maintenance",
                    "Ready to smoothly graduate to Tier 2 as traffic grows"
                ],
                cons=[
                    "Single AZ (no automated instant failover)",
                    "Limited burst CPU headroom on sustained heavy traffic"
                ],
                best_for="Early-stage MVPs, internal tools, hobby projects, and bootstrap pre-revenue startups"
            )
        }

    # -------------------------------------------------------------------------
    # Azure Architecture Options (Including Discova Gold Standard)
    # -------------------------------------------------------------------------
    def _build_azure_options(self, name: str) -> Dict[str, ArchitectureOption]:
        return {
            "enterprise": ArchitectureOption(
                cloud_provider="azure",
                tier_name="enterprise",
                title="Tier 1: Maximum Scaling & High Availability (Enterprise)",
                badge="🛡️ 99.99% SLA • Azure AKS • Zone-Redundant Flexible Postgres • WAF",
                estimated_monthly_cost_min=410.0,
                estimated_monthly_cost_max=650.0,
                max_concurrent_users="50,000+ req/sec (Auto-scales up to 100+ Pods)",
                sla="99.99%",
                rto_rpo="RTO < 2 mins | RPO < 30 secs",
                summary="Enterprise Azure Kubernetes Service (AKS) with Virtual Nodes & KEDA, Zone-Redundant Flexible PostgreSQL, Azure Front Door with WAF, and Redis Enterprise.",
                services=[
                    CloudServiceItem(category="Edge & CDN", service_name="Azure Front Door + WAF", tier_spec="Global Anycast CDN with Managed Ruleset", purpose="SSL offloading, layer 7 protection, and global CDN routing", monthly_cost_usd=45.0),
                    CloudServiceItem(category="Compute", service_name="Azure Kubernetes Service (AKS)", tier_spec="3x Standard_D4s_v5 Nodes (Zone-Redundant)", purpose="Enterprise container microservices orchestration", monthly_cost_usd=195.0),
                    CloudServiceItem(category="Database", service_name="Azure Database for PostgreSQL Flexible Server", tier_spec="Standard_D4ds_v5 (4 vCPU, 16GB RAM) Zone-Redundant HA", purpose="Mission-critical database with automatic standby failover", monthly_cost_usd=140.0),
                    CloudServiceItem(category="Cache", service_name="Azure Cache for Redis", tier_spec="Standard C2 (2.5GB) Multi-AZ", purpose="Distributed session caching and queue management", monthly_cost_usd=75.0),
                    CloudServiceItem(category="Security & Storage", service_name="Azure Key Vault + ACR + Blob Storage", tier_spec="Premium ACR + Managed Identity KeyVault + Hot Blob Storage", purpose="Secret management, container registry, and media storage", monthly_cost_usd=30.0),
                ],
                mermaid_diagram=f"""flowchart TD
    AFD["Azure Front Door + WAF"] --> AKS["Azure Kubernetes Service (AKS)"]
    AKS --> FE["Frontend Pods"]
    AKS --> BE["Backend Pods"]
    BE --> PG[("PostgreSQL Flexible Server (Zone-Redundant HA)")]
    BE --> REDIS[("Azure Redis Cache")]
    BE --> KV["Azure Key Vault (RBAC)"]
""",
                pros=["99.99% Availability with Zone-Redundant compute and database", "Seamless integration with Azure Active Directory and Key Vault Managed Identities"],
                cons=["Higher baseline cost (~$410-$650/mo)"],
                best_for="Enterprise Azure ecosystems, healthcare, compliance-heavy banking, and global scale apps"
            ),
            "growth": ArchitectureOption(
                cloud_provider="azure",
                tier_name="growth",
                title="Tier 2: Growth & Balanced Mid-Scale (Discova Pattern)",
                badge="⚡ 99.9% SLA • Azure Linux App Service • Static Web Apps • KeyVault",
                estimated_monthly_cost_min=95.0,
                estimated_monthly_cost_max=190.0,
                max_concurrent_users="5,000 - 20,000 req/sec (Auto-scales from 2 to 10 instances)",
                sla="99.9%",
                rto_rpo="RTO < 10 mins | RPO < 5 mins",
                summary="The battle-tested Discova architecture: Azure Linux App Service (P1v2/B1), Azure Static Web Apps, Azure Database for PostgreSQL, and Key Vault with automated secret rotation.",
                services=[
                    CloudServiceItem(category="Frontend Hosting", service_name="Azure Static Web Apps", tier_spec="Standard Tier with Global Edge CDN & Custom Domain SSL", purpose="Blazing fast React/Vue frontend SPA hosting", monthly_cost_usd=9.0),
                    CloudServiceItem(category="Backend Compute", service_name="Azure Linux App Service Plan", tier_spec="P1v2 / B1 (Auto-scale 2-10 instances)", purpose="Managed container execution with built-in health probes", monthly_cost_usd=60.0),
                    CloudServiceItem(category="Database", service_name="Azure Database for PostgreSQL Flexible Server", tier_spec="Standard_B2s (2 vCPU, 4GB RAM, 64GB SSD)", purpose="Managed relational storage with automated daily backups", monthly_cost_usd=48.0),
                    CloudServiceItem(category="Security & Storage", service_name="Azure Key Vault + ACR + Storage Account", tier_spec="Standard Tier with Managed Identity Integration", purpose="Zero-secret codebase architecture and container storage", monthly_cost_usd=15.0),
                ],
                mermaid_diagram=f"""flowchart TD
    SWA["Azure Static Web Apps (Frontend)"] --> AS["Azure App Service (Backend API)"]
    AS --> PG[("PostgreSQL Flexible Server")]
    AS --> KV["Azure Key Vault (Secrets)"]
    AS --> ST["Azure Blob Storage"]
""",
                pros=["Proven Discova standard: zero server maintenance and clean separation of frontend & backend", "Strict security with Azure Key Vault secrets and Managed Identities"],
                cons=["App Service plan scaling has a 30s warmup period"],
                best_for="Startups, scale-ups, and modern web platforms seeking enterprise-grade stability"
            ),
            "budget": ArchitectureOption(
                cloud_provider="azure",
                tier_name="budget",
                title="Tier 3: Maximum Cost-Optimized 3-Tier (Budget)",
                badge="💰 99.5% SLA • Azure Container Apps (Serverless) • Free SWA • Burstable DB",
                estimated_monthly_cost_min=22.0,
                estimated_monthly_cost_max=48.0,
                max_concurrent_users="500 - 3,000 req/sec (Scale-to-zero when idle)",
                sla="99.5%",
                rto_rpo="RTO < 30 mins | RPO < 1 hour",
                summary="Serverless Azure Container Apps (scales to 0 when idle) with Azure Static Web Apps Free tier and Burstable B1ms PostgreSQL.",
                services=[
                    CloudServiceItem(category="Frontend", service_name="Azure Static Web Apps", tier_spec="Free Tier (100GB bandwidth, free SSL)", purpose="Static SPA hosting", monthly_cost_usd=0.0),
                    CloudServiceItem(category="Backend", service_name="Azure Container Apps", tier_spec="0.25 vCPU, 0.5GB RAM (Serverless Scale-to-Zero)", purpose="Containerized backend API execution", monthly_cost_usd=12.0),
                    CloudServiceItem(category="Database", service_name="Azure Database for PostgreSQL", tier_spec="Burstable B1ms (1 vCPU, 2GB RAM)", purpose="Entry-level relational database", monthly_cost_usd=18.0),
                    CloudServiceItem(category="Security & Registry", service_name="Key Vault + ACR Basic", tier_spec="Basic Tier", purpose="Secrets and images", monthly_cost_usd=6.0),
                ],
                mermaid_diagram=f"""flowchart TD
    SWA["Azure Static Web Apps (Free)"] --> ACA["Azure Container Apps (Serverless)"]
    ACA --> PG[("PostgreSQL Burstable B1ms")]
""",
                pros=["Extremely cheap ($22 - $48/mo)", "Scale-to-zero keeps idle costs near zero"],
                cons=["Cold start latency (1-3s) after idle periods"],
                best_for="Pre-launch MVPs, portfolio projects, and small internal line-of-business apps"
            )
        }

    # -------------------------------------------------------------------------
    # GCP Architecture Options
    # -------------------------------------------------------------------------
    def _build_gcp_options(self, name: str) -> Dict[str, ArchitectureOption]:
        return {
            "enterprise": ArchitectureOption(
                cloud_provider="gcp",
                tier_name="enterprise",
                title="Tier 1: Maximum Scaling & High Availability (Enterprise)",
                badge="🛡️ 99.99% SLA • GKE Autopilot • Cloud SQL HA • Cloud Armor",
                estimated_monthly_cost_min=380.0,
                estimated_monthly_cost_max=590.0,
                max_concurrent_users="50,000+ req/sec",
                sla="99.99%",
                rto_rpo="RTO < 2 mins | RPO < 30 secs",
                summary="Google Kubernetes Engine (GKE) Autopilot with Cloud Armor WAF, Cloud SQL PostgreSQL Regional HA, and Memorystore Redis.",
                services=[
                    CloudServiceItem(category="Edge & CDN", service_name="Cloud Armor + Cloud CDN + Cloud Load Balancing", tier_spec="Global Anycast Load Balancing", purpose="WAF DDOS filtering and edge routing", monthly_cost_usd=40.0),
                    CloudServiceItem(category="Compute", service_name="GKE Autopilot (Regional)", tier_spec="Fully managed Kubernetes with automatic node provisioning", purpose="Microservices compute", monthly_cost_usd=170.0),
                    CloudServiceItem(category="Database", service_name="Cloud SQL for PostgreSQL", tier_spec="db-custom-4-16384 (Regional HA with Read Replica)", purpose="High-availability relational database", monthly_cost_usd=130.0),
                    CloudServiceItem(category="Cache", service_name="Memorystore for Redis", tier_spec="Standard Tier (High Availability)", purpose="Sub-millisecond caching", monthly_cost_usd=65.0),
                ],
                mermaid_diagram=f"""flowchart TD
    GCLB["Cloud Armor + Global Load Balancer"] --> GKE["GKE Autopilot (Regional)"]
    GKE --> BE["Backend API Pods"]
    GKE --> FE["Frontend Pods"]
    BE --> CSQL[("Cloud SQL PostgreSQL (HA)")]
    BE --> REDIS[("Memorystore Redis")]
""",
                pros=["Google's world-class global Anycast network", "GKE Autopilot eliminates master and node maintenance"],
                cons=["Higher baseline cost (~$380-$590/mo)"],
                best_for="Global web applications, AI/ML-heavy backends, and data-intensive platforms"
            ),
            "growth": ArchitectureOption(
                cloud_provider="gcp",
                tier_name="growth",
                title="Tier 2: Growth & Balanced Mid-Scale (Recommended)",
                badge="⚡ 99.9% SLA • Cloud Run (Serverless) • Cloud SQL • Cloud CDN",
                estimated_monthly_cost_min=85.0,
                estimated_monthly_cost_max=175.0,
                max_concurrent_users="5,000 - 20,000 req/sec",
                sla="99.9%",
                rto_rpo="RTO < 10 mins | RPO < 5 mins",
                summary="Google Cloud Run fully managed serverless containers with Cloud SQL PostgreSQL and Cloud Storage. Fast auto-scaling and zero cluster upkeep.",
                services=[
                    CloudServiceItem(category="Compute", service_name="Google Cloud Run", tier_spec="2-10 container instances (1 vCPU, 2GB RAM)", purpose="Serverless auto-scaling microservices", monthly_cost_usd=45.0),
                    CloudServiceItem(category="Database", service_name="Cloud SQL for PostgreSQL", tier_spec="db-custom-2-7680 (2 vCPU, 7.5GB RAM)", purpose="Managed ACID database storage", monthly_cost_usd=55.0),
                    CloudServiceItem(category="Storage & CDN", service_name="Cloud Storage + Artifact Registry", tier_spec="Regional Storage + Private Registry", purpose="Container images and user file storage", monthly_cost_usd=15.0),
                ],
                mermaid_diagram=f"""flowchart TD
    USER["Users"] --> CR["Google Cloud Run (Auto-Scale)"]
    CR --> CSQL[("Cloud SQL PostgreSQL")]
    CR --> GCS[("Google Cloud Storage")]
""",
                pros=["Lightning fast scale-up speed with Cloud Run", "Zero server patching or cluster management"],
                cons=["Single-region deployment by default"],
                best_for="Modern full-stack web applications and API microservices"
            ),
            "budget": ArchitectureOption(
                cloud_provider="gcp",
                tier_name="budget",
                title="Tier 3: Maximum Cost-Optimized 3-Tier (Budget)",
                badge="💰 99.5% SLA • Cloud Run (Scale-to-Zero) • db-f1-micro • Low Cost",
                estimated_monthly_cost_min=18.0,
                estimated_monthly_cost_max=42.0,
                max_concurrent_users="500 - 3,000 req/sec",
                sla="99.5%",
                rto_rpo="RTO < 30 mins | RPO < 1 hour",
                summary="Cloud Run with scale-to-zero configuration and low-cost db-f1-micro Cloud SQL instance.",
                services=[
                    CloudServiceItem(category="Compute", service_name="Google Cloud Run", tier_spec="0.5 vCPU, 512MB RAM (Min instances: 0)", purpose="Pay-per-request container execution", monthly_cost_usd=8.0),
                    CloudServiceItem(category="Database", service_name="Cloud SQL for PostgreSQL", tier_spec="db-f1-micro (Shared core, 0.6GB RAM)", purpose="Entry-level database", monthly_cost_usd=15.0),
                ],
                mermaid_diagram=f"""flowchart TD
    USER["Users"] --> CR["Cloud Run (Scale to 0)"] --> CSQL[("Cloud SQL db-f1-micro")]
""",
                pros=["Extremely economical ($18 - $42/mo)", "Generous GCP free tier credits"],
                cons=["db-f1-micro has limited RAM"],
                best_for="MVPs, prototypes, side projects, and student developers"
            )
        }

    # -------------------------------------------------------------------------
    # OCI (Oracle Cloud) Architecture Options
    # -------------------------------------------------------------------------
    def _build_oci_options(self, name: str) -> Dict[str, ArchitectureOption]:
        return {
            "enterprise": ArchitectureOption(
                cloud_provider="oci",
                tier_name="enterprise",
                title="Tier 1: Maximum Scaling & High Availability (Enterprise)",
                badge="🛡️ 99.99% SLA • Oracle OKE • Autonomous Database HA • OCI WAF",
                estimated_monthly_cost_min=290.0,
                estimated_monthly_cost_max=480.0,
                max_concurrent_users="50,000+ req/sec",
                sla="99.99%",
                rto_rpo="RTO < 2 mins | RPO < 30 secs",
                summary="Oracle Container Engine for Kubernetes (OKE) with OCI Autonomous Database Transaction Processing and OCI Load Balancing.",
                services=[
                    CloudServiceItem(category="Compute", service_name="Oracle OKE (Kubernetes)", tier_spec="3x E4.Flex (4 OCPU, 32GB RAM)", purpose="High-performance container compute", monthly_cost_usd=140.0),
                    CloudServiceItem(category="Database", service_name="OCI Autonomous Transaction Processing", tier_spec="1 ECPU Auto-Scaling to 4 ECPU with Data Guard", purpose="Self-tuning enterprise database", monthly_cost_usd=120.0),
                ],
                mermaid_diagram=f"""flowchart TD
    LB["OCI Load Balancer"] --> OKE["Oracle OKE Kubernetes"]
    OKE --> ADB[("Oracle Autonomous Database")]
""",
                pros=["Unbeatable compute-to-price performance on OCI E4/Ampere", "Zero-management Autonomous Database"],
                cons=["Smaller third-party ecosystem compared to AWS/Azure"],
                best_for="High-compute enterprise workloads, database heavy apps, and FinTech"
            ),
            "growth": ArchitectureOption(
                cloud_provider="oci",
                tier_name="growth",
                title="Tier 2: Growth & Balanced Mid-Scale (Recommended)",
                badge="⚡ 99.9% SLA • OCI Container Instances • Managed MySQL/Postgres",
                estimated_monthly_cost_min=60.0,
                estimated_monthly_cost_max=130.0,
                max_concurrent_users="5,000 - 20,000 req/sec",
                sla="99.9%",
                rto_rpo="RTO < 10 mins | RPO < 5 mins",
                summary="OCI Container Instances (Serverless) with Managed PostgreSQL Database and Object Storage.",
                services=[
                    CloudServiceItem(category="Compute", service_name="OCI Container Instances", tier_spec="2x Instances (2 OCPU, 8GB RAM)", purpose="Serverless container hosting", monthly_cost_usd=35.0),
                    CloudServiceItem(category="Database", service_name="OCI Database with PostgreSQL", tier_spec="2 OCPU, 16GB RAM", purpose="Managed PostgreSQL", monthly_cost_usd=40.0),
                ],
                mermaid_diagram=f"""flowchart TD
    LB["OCI Load Balancer"] --> CI["OCI Container Instances"] --> PG[("OCI PostgreSQL")]
""",
                pros=["Extremely cost-effective for mid-tier bandwidth and RAM", "Low egress fees"],
                cons=["Regional availability zones vary by region"],
                best_for="Mid-scale applications seeking maximal compute per dollar"
            ),
            "budget": ArchitectureOption(
                cloud_provider="oci",
                tier_name="budget",
                title="Tier 3: Maximum Cost-Optimized 3-Tier (OCI Always Free)",
                badge="💰 99.5% SLA • Ampere A1 (4 OCPU, 24GB RAM) • Always Free Tier",
                estimated_monthly_cost_min=0.0,
                estimated_monthly_cost_max=20.0,
                max_concurrent_users="1,000 - 5,000 req/sec",
                sla="99.5%",
                rto_rpo="RTO < 30 mins | RPO < 1 hour",
                summary="Leveraging OCI's industry-leading Always Free tier: 4 OCPU, 24GB RAM ARM compute + Autonomous Database Free tier.",
                services=[
                    CloudServiceItem(category="Compute", service_name="OCI Ampere A1 Compute", tier_spec="4 OCPU, 24GB RAM (Always Free Eligible)", purpose="Powerful container host", monthly_cost_usd=0.0),
                    CloudServiceItem(category="Database", service_name="OCI Autonomous Database Free", tier_spec="20GB Storage Always Free", purpose="Free transactional database", monthly_cost_usd=0.0),
                ],
                mermaid_diagram=f"""flowchart TD
    USER["Users"] --> A1["OCI Ampere A1 (24GB RAM Free)"] --> ADB[("Autonomous DB Free")]
""",
                pros=["Literally $0.00 / month on eligible free tier", "Generous 24GB RAM allowance"],
                cons=["ARM64 architecture requires multi-arch docker builds"],
                best_for="Bootstrapped founders, students, and zero-budget productions"
            )
        }

    # -------------------------------------------------------------------------
    # Pure Kubernetes (Cloud Agnostic / Bare Metal / Kind)
    # -------------------------------------------------------------------------
    def _build_k8s_options(self, name: str) -> Dict[str, ArchitectureOption]:
        return {
            "enterprise": ArchitectureOption(
                cloud_provider="k8s",
                tier_name="enterprise",
                title="Tier 1: Cloud-Agnostic Kubernetes Multi-AZ Cluster",
                badge="🛡️ 99.99% SLA • CNCF Certified • Ingress Nginx • Cert-Manager • HPA",
                estimated_monthly_cost_min=250.0,
                estimated_monthly_cost_max=450.0,
                max_concurrent_users="50,000+ req/sec",
                sla="99.99%",
                rto_rpo="RTO < 2 mins | RPO < 1 min",
                summary="Production-grade cloud-agnostic Kubernetes manifest suite with HPA autoscaling, Ingress Nginx, PodDisruptionBudgets, NetworkPolicies, and OpenTelemetry.",
                services=[
                    CloudServiceItem(category="Cluster", service_name="Kubernetes v1.30+", tier_spec="Multi-Master / Multi-Worker Cluster", purpose="Container orchestration", monthly_cost_usd=200.0),
                    CloudServiceItem(category="Ingress & TLS", service_name="Nginx Ingress + Cert-Manager", tier_spec="Let's Encrypt Automated SSL", purpose="Traffic routing & SSL", monthly_cost_usd=30.0),
                ],
                mermaid_diagram=f"""flowchart TD
    ING["Nginx Ingress (Cert-Manager TLS)"] --> FE["Frontend Service"]
    ING --> BE["Backend Service"]
    BE --> DB[("PostgreSQL StatefulSet / External DB")]
""",
                pros=["100% portable across any cloud or on-premise data center", "No vendor lock-in"],
                cons=["Requires self-managed backup and node maintenance"],
                best_for="Multi-cloud, on-premises data centers, or cloud-agnostic platform teams"
            ),
            "growth": ArchitectureOption(
                cloud_provider="k8s",
                tier_name="growth",
                title="Tier 2: Standard Managed Kubernetes Microservices",
                badge="⚡ 99.9% SLA • Helm Chart • Golden Signals • HPA Autoscaling",
                estimated_monthly_cost_min=90.0,
                estimated_monthly_cost_max=180.0,
                max_concurrent_users="5,000 - 20,000 req/sec",
                sla="99.9%",
                rto_rpo="RTO < 10 mins | RPO < 5 mins",
                summary="Standard Kubernetes deployment with Helm packaging, ClusterIP services, and OpenTelemetry Grafana monitoring.",
                services=[
                    CloudServiceItem(category="Compute", service_name="Managed Kubernetes Nodes", tier_spec="2x Worker Nodes (4 vCPU, 8GB RAM)", purpose="Application workloads", monthly_cost_usd=100.0),
                ],
                mermaid_diagram=f"""flowchart TD
    ING["Ingress"] --> BE["Backend Pods"] --> DB[("Database")]
""",
                pros=["Clean Helm packaging and multi-environment staging/prod values"],
                cons=["Moderate cluster cost"],
                best_for="Teams standardizing on Kubernetes across dev and prod"
            ),
            "budget": ArchitectureOption(
                cloud_provider="k8s",
                tier_name="budget",
                title="Tier 3: Lightweight Kubernetes (K3s / Single Node)",
                badge="💰 99.5% SLA • K3s Lightweight • Single Node • Ultra-Low Overhead",
                estimated_monthly_cost_min=15.0,
                estimated_monthly_cost_max=35.0,
                max_concurrent_users="500 - 2,000 req/sec",
                sla="99.5%",
                rto_rpo="RTO < 30 mins | RPO < 1 hour",
                summary="Lightweight K3s / Single Node Kubernetes with local persistent volume claims.",
                services=[
                    CloudServiceItem(category="Compute", service_name="K3s Single Node", tier_spec="1x VPS (2 vCPU, 4GB RAM)", purpose="Lightweight Kubernetes", monthly_cost_usd=20.0),
                ],
                mermaid_diagram=f"""flowchart TD
    K3S["K3s Node"] --> BE["App Pod"] --> DB[("Local DB")]
""",
                pros=["Full Kubernetes API capabilities at minimal cost", "Fast local/edge testing"],
                cons=["Single point of failure on node crash"],
                best_for="Edge deployments, staging environments, and budget hosting"
            )
        }
