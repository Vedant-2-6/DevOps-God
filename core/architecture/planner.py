"""
Dynamic Architecture Planner:
Generates truly personalized 3-tier cloud architectures (Enterprise HA, Growth Mid-Scale, Budget Cost-Optimized)
across AWS, Azure, GCP, OCI, and Kubernetes after Deep AST & Dependency Inspection.
"""
from typing import Dict, Any, List, Optional
from pathlib import Path
from core.architecture.models import ArchitectureOption, CloudServiceItem, ArchitecturePlan
from core.architecture.inspector import DeepCodebaseInspector, CodebaseFingerprint


class ArchitecturePlanner:
    def __init__(self):
        self.inspector = DeepCodebaseInspector()

    def plan(
        self,
        project_name: str,
        cloud_provider: str = "aws",
        root_dir: str = ".",
        fingerprint: Optional[CodebaseFingerprint] = None
    ) -> ArchitecturePlan:
        cloud = cloud_provider.lower().strip()
        if cloud not in ["aws", "azure", "gcp", "oci", "k8s"]:
            cloud = "aws"

        # 1. Perform Deep Codebase Inspection if not provided
        if not fingerprint:
            fingerprint = self.inspector.inspect(root_dir)
            if project_name not in (".", "", "app"):
                fingerprint.project_name = project_name

        detected_frameworks = {
            s.name: f"{s.runtime} ({s.framework})" for s in fingerprint.services
        }
        if not detected_frameworks:
            detected_frameworks = {"main": fingerprint.primary_language}

        # 2. Dynamically build tailored options
        options = {}
        if cloud == "aws":
            options = self._build_aws_options(fingerprint)
        elif cloud == "azure":
            options = self._build_azure_options(fingerprint)
        elif cloud == "gcp":
            options = self._build_gcp_options(fingerprint)
        elif cloud == "oci":
            options = self._build_oci_options(fingerprint)
        elif cloud == "k8s":
            options = self._build_k8s_options(fingerprint)

        return ArchitecturePlan(
            project_name=fingerprint.project_name,
            detected_frameworks=detected_frameworks,
            fingerprint=fingerprint,
            options=options,
            recommended_tier="growth"
        )

    # -------------------------------------------------------------------------
    # Helper: Resolve Database Names & Specs
    # -------------------------------------------------------------------------
    def _resolve_db_selection(self, fp: CodebaseFingerprint, cloud: str, tier: str) -> CloudServiceItem:
        has_mongo = "mongodb" in fp.databases
        has_pg = "postgresql" in fp.databases
        has_mysql = "mysql" in fp.databases

        if cloud == "aws":
            if has_mongo:
                if tier == "enterprise":
                    return CloudServiceItem(category="Database (NoSQL)", service_name="Amazon DocumentDB (MongoDB API)", tier_spec="3-Node Multi-AZ Cluster (db.r6g.large)", purpose="Enterprise managed MongoDB compatible database", monthly_cost_usd=165.0)
                elif tier == "growth":
                    return CloudServiceItem(category="Database (NoSQL)", service_name="Amazon DocumentDB / MongoDB Atlas", tier_spec="db.t4g.medium (2 vCPU, 4GB RAM)", purpose="Managed MongoDB storage", monthly_cost_usd=70.0)
                else:
                    return CloudServiceItem(category="Database (NoSQL)", service_name="MongoDB Atlas Shared / t4g.micro", tier_spec="Shared M0/M2 or db.t4g.micro", purpose="Low cost MongoDB instance", monthly_cost_usd=15.0)
            elif has_mysql:
                if tier == "enterprise":
                    return CloudServiceItem(category="Database (Relational)", service_name="Amazon Aurora MySQL Serverless v2", tier_spec="Multi-AZ 0.5-16 ACUs", purpose="Enterprise MySQL database with instant failover", monthly_cost_usd=130.0)
                elif tier == "growth":
                    return CloudServiceItem(category="Database (Relational)", service_name="Amazon RDS MySQL", tier_spec="db.t4g.medium Multi-AZ", purpose="Managed MySQL relational storage", monthly_cost_usd=58.0)
                else:
                    return CloudServiceItem(category="Database (Relational)", service_name="Amazon RDS MySQL", tier_spec="db.t4g.micro Single-AZ", purpose="Entry-level MySQL database", monthly_cost_usd=18.0)
            else: # Default or Postgres
                if tier == "enterprise":
                    return CloudServiceItem(category="Database (Relational)", service_name="Amazon Aurora PostgreSQL Serverless v2", tier_spec="Multi-AZ 0.5-16 ACUs", purpose="Enterprise PostgreSQL with automated failover", monthly_cost_usd=135.0)
                elif tier == "growth":
                    return CloudServiceItem(category="Database (Relational)", service_name="Amazon RDS PostgreSQL", tier_spec="db.t4g.medium Multi-AZ", purpose="Managed PostgreSQL relational storage", monthly_cost_usd=58.0)
                else:
                    return CloudServiceItem(category="Database (Relational)", service_name="Amazon RDS PostgreSQL", tier_spec="db.t4g.micro Single-AZ", purpose="Entry-level PostgreSQL database", monthly_cost_usd=18.0)

        elif cloud == "azure":
            if has_mongo:
                if tier == "enterprise":
                    return CloudServiceItem(category="Database (NoSQL)", service_name="Azure Cosmos DB (MongoDB vCore)", tier_spec="M30 (4 vCPU, 16GB RAM) High Availability", purpose="Dedicated MongoDB API cluster with 99.99% SLA", monthly_cost_usd=175.0)
                elif tier == "growth":
                    return CloudServiceItem(category="Database (NoSQL)", service_name="Azure Cosmos DB (MongoDB vCore)", tier_spec="M10 (1 vCPU, 4GB RAM) / MongoDB Atlas", purpose="Managed MongoDB compatible database", monthly_cost_usd=65.0)
                else:
                    return CloudServiceItem(category="Database (NoSQL)", service_name="Azure Cosmos DB Serverless (Mongo API)", tier_spec="Pay-per-RU Serverless", purpose="Zero idle cost MongoDB storage", monthly_cost_usd=12.0)
            elif has_mysql:
                if tier == "enterprise":
                    return CloudServiceItem(category="Database (Relational)", service_name="Azure Database for MySQL Flexible Server", tier_spec="Standard_D4ds_v5 Zone-Redundant", purpose="Enterprise MySQL with automatic failover", monthly_cost_usd=135.0)
                elif tier == "growth":
                    return CloudServiceItem(category="Database (Relational)", service_name="Azure Database for MySQL Flexible Server", tier_spec="Standard_B2s (2 vCPU, 4GB RAM)", purpose="Managed MySQL database", monthly_cost_usd=48.0)
                else:
                    return CloudServiceItem(category="Database (Relational)", service_name="Azure Database for MySQL Flexible Server", tier_spec="Burstable B1ms (1 vCPU, 2GB RAM)", purpose="Low cost MySQL database", monthly_cost_usd=18.0)
            else:
                if tier == "enterprise":
                    return CloudServiceItem(category="Database (Relational)", service_name="Azure Database for PostgreSQL Flexible Server", tier_spec="Standard_D4ds_v5 Zone-Redundant", purpose="Enterprise PostgreSQL with automatic standby failover", monthly_cost_usd=140.0)
                elif tier == "growth":
                    return CloudServiceItem(category="Database (Relational)", service_name="Azure Database for PostgreSQL Flexible Server", tier_spec="Standard_B2s (2 vCPU, 4GB RAM)", purpose="Managed PostgreSQL with automated backups", monthly_cost_usd=48.0)
                else:
                    return CloudServiceItem(category="Database (Relational)", service_name="Azure Database for PostgreSQL Flexible Server", tier_spec="Burstable B1ms (1 vCPU, 2GB RAM)", purpose="Low cost PostgreSQL database", monthly_cost_usd=18.0)

        elif cloud == "gcp":
            if has_mongo:
                if tier == "enterprise":
                    return CloudServiceItem(category="Database (NoSQL)", service_name="MongoDB Atlas on Google Cloud (Dedicated)", tier_spec="M30 Regional Replica Set", purpose="Enterprise MongoDB cluster", monthly_cost_usd=150.0)
                elif tier == "growth":
                    return CloudServiceItem(category="Database (NoSQL)", service_name="MongoDB Atlas on Google Cloud (General)", tier_spec="M10 (2 vCPU, 2GB RAM)", purpose="Managed MongoDB storage", monthly_cost_usd=60.0)
                else:
                    return CloudServiceItem(category="Database (NoSQL)", service_name="MongoDB Atlas Shared / Cloud Firestore", tier_spec="Shared M0/M2 or Firestore Serverless", purpose="Pay-as-you-go document database", monthly_cost_usd=10.0)
            else:
                if tier == "enterprise":
                    return CloudServiceItem(category="Database (Relational)", service_name="Cloud SQL for PostgreSQL", tier_spec="db-custom-4-16384 (Regional HA)", purpose="Enterprise relational database", monthly_cost_usd=130.0)
                elif tier == "growth":
                    return CloudServiceItem(category="Database (Relational)", service_name="Cloud SQL for PostgreSQL", tier_spec="db-custom-2-7680 (2 vCPU, 7.5GB RAM)", purpose="Managed PostgreSQL", monthly_cost_usd=55.0)
                else:
                    return CloudServiceItem(category="Database (Relational)", service_name="Cloud SQL for PostgreSQL", tier_spec="db-f1-micro (Shared core)", purpose="Low cost database", monthly_cost_usd=15.0)

        else: # OCI / K8s
            if tier == "enterprise":
                return CloudServiceItem(category="Database", service_name="OCI Autonomous Transaction Processing", tier_spec="1-4 ECPU Auto-Scaling Data Guard", purpose="Self-tuning database with zero downtime", monthly_cost_usd=120.0)
            elif tier == "growth":
                return CloudServiceItem(category="Database", service_name="OCI Managed PostgreSQL / MySQL", tier_spec="2 OCPU, 16GB RAM", purpose="Managed relational database", monthly_cost_usd=40.0)
            else:
                return CloudServiceItem(category="Database", service_name="OCI Autonomous Database Free", tier_spec="20GB Storage (Always Free)", purpose="Free transactional database", monthly_cost_usd=0.0)

    # -------------------------------------------------------------------------
    # AWS Dynamic Architecture Options
    # -------------------------------------------------------------------------
    def _build_aws_options(self, fp: CodebaseFingerprint) -> Dict[str, ArchitectureOption]:
        db_ent = self._resolve_db_selection(fp, "aws", "enterprise")
        db_growth = self._resolve_db_selection(fp, "aws", "growth")
        db_budget = self._resolve_db_selection(fp, "aws", "budget")

        # Dynamic compute description based on OCR / memory profile
        mem_tag = f"{fp.recommended_memory_mb}MB - {fp.recommended_memory_mb * 2}MB RAM per instance"
        compute_desc = f"Serverless ECS Fargate with {fp.recommended_vcpu} vCPU, {mem_tag}"

        # 1. Enterprise Option
        ent_services = [
            CloudServiceItem(category="Edge & CDN", service_name="CloudFront + AWS WAF + Route53", tier_spec="Global Anycast POPs with DDOS Protection", purpose="Global asset acceleration, SSL termination, and WAF protection", monthly_cost_usd=45.0),
            CloudServiceItem(category="Compute", service_name="Amazon EKS + Karpenter", tier_spec=f"3x m6i.large Multi-AZ Nodes ({mem_tag} headroom)", purpose="Enterprise Kubernetes container orchestration", monthly_cost_usd=210.0),
            db_ent,
        ]
        if "redis" in fp.databases or fp.has_websockets:
            ent_services.append(CloudServiceItem(category="Cache & Real-Time", service_name="Amazon ElastiCache Redis", tier_spec="cache.t4g.medium Multi-AZ Cluster (Socket.io Adapter)", purpose="Sub-millisecond state, cache, and WebSocket pub/sub", monthly_cost_usd=68.0))
        if fp.has_file_uploads or fp.uses_cloud_storage_sdk:
            ent_services.append(CloudServiceItem(category="Object Storage", service_name="Amazon S3 (Encrypted AES256)", tier_spec="S3 Standard with Lifecycle & Presigned URLs", purpose="Media uploads storage (replaces ephemeral container disk)", monthly_cost_usd=15.0))
        ent_services.append(CloudServiceItem(category="Observability", service_name="AWS Managed Prometheus & Grafana", tier_spec="OpenTelemetry traces, logs, and Golden Signal metrics", purpose="Full-stack telemetry and proactive SLO alerting", monthly_cost_usd=35.0))

        ent_total = sum(s.monthly_cost_usd for s in ent_services)

        # 2. Growth Option
        growth_services = [
            CloudServiceItem(category="Edge & CDN", service_name="Application Load Balancer + ACM", tier_spec="Multi-AZ ALB with free SSL Certificates", purpose="Traffic distribution and health probe monitoring", monthly_cost_usd=28.0),
            CloudServiceItem(category="Compute", service_name="Amazon ECS on AWS Fargate", tier_spec=f"2x Tasks ({compute_desc}) auto-scaling to 10 tasks", purpose="Serverless container execution without EC2 maintenance", monthly_cost_usd=55.0),
            db_growth,
        ]
        if "redis" in fp.databases or fp.has_websockets:
            growth_services.append(CloudServiceItem(category="Cache & Real-Time", service_name="Amazon ElastiCache Redis", tier_spec="cache.t4g.small Single-Node", purpose="Session state and WebSocket synchronization", monthly_cost_usd=32.0))
        if fp.has_file_uploads or fp.uses_cloud_storage_sdk:
            growth_services.append(CloudServiceItem(category="Object Storage", service_name="Amazon S3", tier_spec="S3 Standard for uploads", purpose="Decoupled media storage", monthly_cost_usd=8.0))
        growth_services.append(CloudServiceItem(category="Registry & Secrets", service_name="Amazon ECR + SSM Parameter Store", tier_spec="ECR Basic + SSM Parameter Store (Free)", purpose="Container registry and secure credentials", monthly_cost_usd=5.0))

        growth_total = sum(s.monthly_cost_usd for s in growth_services)

        # 3. Budget Option
        budget_services = [
            CloudServiceItem(category="Compute", service_name="AWS App Runner / ECS Fargate Spot", tier_spec=f"0.25 vCPU, {fp.recommended_memory_mb}MB RAM (Scale-to-min on idle)", purpose="Lightweight serverless container hosting", monthly_cost_usd=15.0),
            db_budget,
            CloudServiceItem(category="Storage & Config", service_name="Amazon S3 + SSM", tier_spec="S3 Standard + SSM Parameter Store", purpose="Uploads and configuration secrets", monthly_cost_usd=4.0),
        ]
        budget_total = sum(s.monthly_cost_usd for s in budget_services)

        return {
            "enterprise": ArchitectureOption(
                cloud_provider="aws",
                tier_name="enterprise",
                title="Tier 1: Maximum Scaling & High Availability (Enterprise)",
                badge="🛡️ 99.99% SLA • Multi-AZ Cluster • Auto-Healing • Zero-Downtime",
                estimated_monthly_cost_min=ent_total,
                estimated_monthly_cost_max=ent_total * 1.35,
                max_concurrent_users="50,000+ req/sec (Auto-scales up to 100+ Pods)",
                sla="99.99%",
                rto_rpo="RTO < 2 mins | RPO < 30 secs",
                summary=f"Enterprise Amazon EKS cluster tailored for {fp.primary_language} with {db_ent.service_name}, CloudFront global WAF, and ElastiCache Redis.",
                services=ent_services,
                mermaid_diagram=f"""flowchart TD
    CF["CloudFront + AWS WAF"] --> ALB["Application Load Balancer"]
    ALB --> EKS["Amazon EKS Cluster (Multi-AZ)"]
    EKS --> BE["{fp.project_name} Backend Pods"]
    BE --> DB[("{db_ent.service_name}")]
    BE --> S3[("Amazon S3 (Encrypted Storage)")]
""",
                pros=["99.99% High Availability with automated multi-AZ failover", "Infinite horizontal scale handling viral user spikes via Karpenter", f"Deeply tuned for {fp.primary_language} and {db_ent.service_name}"],
                cons=["Higher baseline cost", "Requires Kubernetes familiarity"],
                best_for="High-traffic consumer apps, FinTech, e-commerce, or mission-critical enterprise platforms"
            ),
            "growth": ArchitectureOption(
                cloud_provider="aws",
                tier_name="growth",
                title="Tier 2: Growth & Balanced Mid-Scale (Recommended)",
                badge="⚡ 99.9% SLA • Serverless ECS Fargate • Managed Data Tier • Cost-Efficient",
                estimated_monthly_cost_min=growth_total,
                estimated_monthly_cost_max=growth_total * 1.3,
                max_concurrent_users="5,000 - 20,000 req/sec (Auto-scales from 2 to 10 tasks)",
                sla="99.9%",
                rto_rpo="RTO < 10 mins | RPO < 5 mins",
                summary=f"Serverless Amazon ECS Fargate with ALB, {db_growth.service_name}, and S3 storage. Zero server patching or cluster upkeep.",
                services=growth_services,
                mermaid_diagram=f"""flowchart TD
    ALB["Application Load Balancer"] --> ECS["Amazon ECS Fargate (Auto-Scale)"]
    ECS --> BE["{fp.project_name} Backend Task"]
    BE --> DB[("{db_growth.service_name}")]
    BE --> S3[("Amazon S3")]
""",
                pros=["Zero cluster management overhead — fully serverless compute", f"Pre-configured for {db_growth.service_name} and rightsized memory allocation", "Effortless auto-scaling with predictable monthly spend"],
                cons=["Single-region resilience by default"],
                best_for="Startups with initial traction, SaaS products, and growing business platforms"
            ),
            "budget": ArchitectureOption(
                cloud_provider="aws",
                tier_name="budget",
                title="Tier 3: Maximum Cost-Optimized 3-Tier (Budget)",
                badge="💰 99.5% SLA • AWS App Runner / Fargate • Micro DB • Ultra-Low Cost",
                estimated_monthly_cost_min=budget_total,
                estimated_monthly_cost_max=budget_total * 1.25,
                max_concurrent_users="500 - 3,000 req/sec (Scales on demand)",
                sla="99.5%",
                rto_rpo="RTO < 30 mins | RPO < 1 hour",
                summary=f"Ultra lean setup using AWS App Runner with {db_budget.service_name} and S3 storage.",
                services=budget_services,
                mermaid_diagram=f"""flowchart TD
    AR["AWS App Runner (Auto-HTTPS)"] --> BE["{fp.project_name} Container"]
    BE --> DB[("{db_budget.service_name}")]
    BE --> S3[("Amazon S3")]
""",
                pros=["Lowest possible monthly spend ($28 - $55/mo)", "Zero infrastructure operational maintenance", "Ready to seamlessly upgrade as traffic expands"],
                cons=["Single AZ without automatic instant failover"],
                best_for="Early-stage MVPs, internal tools, hobby projects, and bootstrap pre-revenue startups"
            )
        }

    # -------------------------------------------------------------------------
    # Azure Dynamic Architecture Options
    # -------------------------------------------------------------------------
    def _build_azure_options(self, fp: CodebaseFingerprint) -> Dict[str, ArchitectureOption]:
        db_ent = self._resolve_db_selection(fp, "azure", "enterprise")
        db_growth = self._resolve_db_selection(fp, "azure", "growth")
        db_budget = self._resolve_db_selection(fp, "azure", "budget")

        # 1. Enterprise Option
        ent_services = [
            CloudServiceItem(category="Edge & CDN", service_name="Azure Front Door + WAF", tier_spec="Global Anycast CDN with Managed Ruleset", purpose="SSL offloading and Layer 7 protection", monthly_cost_usd=45.0),
            CloudServiceItem(category="Compute", service_name="Azure Kubernetes Service (AKS)", tier_spec="3x Standard_D4s_v5 Nodes (Zone-Redundant)", purpose="Enterprise container microservices orchestration", monthly_cost_usd=195.0),
            db_ent,
        ]
        if "redis" in fp.databases or fp.has_websockets:
            ent_services.append(CloudServiceItem(category="Cache & Real-Time", service_name="Azure Cache for Redis", tier_spec="Standard C2 (2.5GB) Multi-AZ", purpose="Distributed session caching & WebSocket adapter", monthly_cost_usd=75.0))
        if fp.has_file_uploads or fp.uses_cloud_storage_sdk:
            ent_services.append(CloudServiceItem(category="Storage", service_name="Azure Blob Storage", tier_spec="Hot Tier with CORS & SAS Tokens", purpose="Decoupled media uploads", monthly_cost_usd=12.0))
        ent_services.append(CloudServiceItem(category="Security & Registry", service_name="Azure Key Vault + ACR Premium", tier_spec="RBAC KeyVault + Geo-Replicated ACR", purpose="Secrets management & container images", monthly_cost_usd=25.0))

        ent_total = sum(s.monthly_cost_usd for s in ent_services)

        # 2. Growth Option (Discova Standard)
        growth_services = [
            CloudServiceItem(category="Frontend Hosting", service_name="Azure Static Web Apps", tier_spec="Standard Tier with Global Edge CDN", purpose="Fast React/Vue frontend SPA hosting", monthly_cost_usd=9.0),
            CloudServiceItem(category="Backend Compute", service_name="Azure Linux App Service Plan", tier_spec="P1v2 / B1 (Auto-scale 2-10 instances)", purpose="Managed container execution with health probes", monthly_cost_usd=60.0),
            db_growth,
        ]
        if "redis" in fp.databases or fp.has_websockets:
            growth_services.append(CloudServiceItem(category="Cache & Real-Time", service_name="Azure Cache for Redis", tier_spec="Basic C1 (1GB)", purpose="WebSocket synchronization and caching", monthly_cost_usd=28.0))
        if fp.has_file_uploads or fp.uses_cloud_storage_sdk:
            growth_services.append(CloudServiceItem(category="Storage", service_name="Azure Blob Storage", tier_spec="Storage Account Standard", purpose="Decoupled file storage", monthly_cost_usd=6.0))
        growth_services.append(CloudServiceItem(category="Security & Registry", service_name="Azure Key Vault + ACR", tier_spec="Standard KeyVault + Basic ACR", purpose="Zero-secret codebase architecture", monthly_cost_usd=12.0))

        growth_total = sum(s.monthly_cost_usd for s in growth_services)

        # 3. Budget Option
        budget_services = [
            CloudServiceItem(category="Frontend", service_name="Azure Static Web Apps", tier_spec="Free Tier (100GB bandwidth, free SSL)", purpose="Static SPA hosting", monthly_cost_usd=0.0),
            CloudServiceItem(category="Backend", service_name="Azure Container Apps", tier_spec=f"0.25 vCPU, {fp.recommended_memory_mb}MB (Serverless Scale-to-Zero)", purpose="Containerized backend API execution", monthly_cost_usd=12.0),
            db_budget,
            CloudServiceItem(category="Security & Registry", service_name="Key Vault + ACR Basic", tier_spec="Basic Tier", purpose="Secrets and container images", monthly_cost_usd=6.0),
        ]
        budget_total = sum(s.monthly_cost_usd for s in budget_services)

        return {
            "enterprise": ArchitectureOption(
                cloud_provider="azure",
                tier_name="enterprise",
                title="Tier 1: Maximum Scaling & High Availability (Enterprise)",
                badge="🛡️ 99.99% SLA • Azure AKS • Managed Database HA • Front Door WAF",
                estimated_monthly_cost_min=ent_total,
                estimated_monthly_cost_max=ent_total * 1.35,
                max_concurrent_users="50,000+ req/sec (Auto-scales up to 100+ Pods)",
                sla="99.99%",
                rto_rpo="RTO < 2 mins | RPO < 30 secs",
                summary=f"Enterprise Azure Kubernetes Service (AKS) configured for {fp.primary_language} with {db_ent.service_name}, Front Door WAF, and Key Vault Managed Identities.",
                services=ent_services,
                mermaid_diagram=f"""flowchart TD
    AFD["Azure Front Door + WAF"] --> AKS["Azure Kubernetes Service (AKS)"]
    AKS --> BE["{fp.project_name} Backend Pods"]
    BE --> DB[("{db_ent.service_name}")]
    BE --> KV["Azure Key Vault (RBAC)"]
    BE --> ST["Azure Blob Storage"]
""",
                pros=["99.99% Availability with Zone-Redundant compute and data", f"Native alignment with {db_ent.service_name}", "Seamless integration with Key Vault Managed Identities"],
                cons=["Higher baseline spend"],
                best_for="Enterprise Azure ecosystems, compliance-heavy banking, and global scale apps"
            ),
            "growth": ArchitectureOption(
                cloud_provider="azure",
                tier_name="growth",
                title="Tier 2: Growth & Balanced Mid-Scale (Discova Pattern)",
                badge="⚡ 99.9% SLA • Azure Linux App Service • Static Web Apps • KeyVault",
                estimated_monthly_cost_min=growth_total,
                estimated_monthly_cost_max=growth_total * 1.3,
                max_concurrent_users="5,000 - 20,000 req/sec (Auto-scales from 2 to 10 instances)",
                sla="99.9%",
                rto_rpo="RTO < 10 mins | RPO < 5 mins",
                summary=f"The battle-tested Discova architecture: Azure Linux App Service, Azure Static Web Apps, {db_growth.service_name}, and Key Vault.",
                services=growth_services,
                mermaid_diagram=f"""flowchart TD
    SWA["Azure Static Web Apps"] --> AS["Azure App Service ({fp.project_name})"]
    AS --> DB[("{db_growth.service_name}")]
    AS --> KV["Azure Key Vault"]
    AS --> ST["Azure Blob Storage"]
""",
                pros=["Proven Discova standard: zero server maintenance and clean separation of frontend & backend", f"Tailored data layer: {db_growth.service_name}", "Strict security with Key Vault secrets and Managed Identities"],
                cons=["App Service plan scaling has a 30s warmup period"],
                best_for="Startups, scale-ups, and modern web platforms seeking enterprise-grade stability"
            ),
            "budget": ArchitectureOption(
                cloud_provider="azure",
                tier_name="budget",
                title="Tier 3: Maximum Cost-Optimized 3-Tier (Budget)",
                badge="💰 99.5% SLA • Azure Container Apps (Serverless) • Free SWA • Burstable DB",
                estimated_monthly_cost_min=budget_total,
                estimated_monthly_cost_max=budget_total * 1.25,
                max_concurrent_users="500 - 3,000 req/sec (Scale-to-zero when idle)",
                sla="99.5%",
                rto_rpo="RTO < 30 mins | RPO < 1 hour",
                summary=f"Serverless Azure Container Apps (scales to 0 when idle) with Azure Static Web Apps Free tier and {db_budget.service_name}.",
                services=budget_services,
                mermaid_diagram=f"""flowchart TD
    SWA["Azure Static Web Apps (Free)"] --> ACA["Azure Container Apps (Serverless)"]
    ACA --> DB[("{db_budget.service_name}")]
""",
                pros=["Extremely economical", "Scale-to-zero keeps idle costs near zero"],
                cons=["Cold start latency (1-3s) after idle periods"],
                best_for="Pre-launch MVPs, portfolio projects, and small internal line-of-business apps"
            )
        }

    # -------------------------------------------------------------------------
    # GCP Dynamic Architecture Options
    # -------------------------------------------------------------------------
    def _build_gcp_options(self, fp: CodebaseFingerprint) -> Dict[str, ArchitectureOption]:
        db_ent = self._resolve_db_selection(fp, "gcp", "enterprise")
        db_growth = self._resolve_db_selection(fp, "gcp", "growth")
        db_budget = self._resolve_db_selection(fp, "gcp", "budget")

        ent_services = [
            CloudServiceItem(category="Edge & CDN", service_name="Cloud Armor + Cloud CDN + Load Balancing", tier_spec="Global Anycast Load Balancing", purpose="WAF DDOS filtering and edge routing", monthly_cost_usd=40.0),
            CloudServiceItem(category="Compute", service_name="GKE Autopilot (Regional)", tier_spec="Fully managed Kubernetes with automatic node sizing", purpose="Microservices compute", monthly_cost_usd=170.0),
            db_ent,
        ]
        if "redis" in fp.databases or fp.has_websockets:
            ent_services.append(CloudServiceItem(category="Cache & Real-Time", service_name="Memorystore for Redis", tier_spec="Standard Tier HA", purpose="Sub-millisecond caching & WebSocket pub/sub", monthly_cost_usd=65.0))
        if fp.has_file_uploads or fp.uses_cloud_storage_sdk:
            ent_services.append(CloudServiceItem(category="Storage", service_name="Google Cloud Storage", tier_spec="Regional Bucket", purpose="Media uploads", monthly_cost_usd=10.0))

        ent_total = sum(s.monthly_cost_usd for s in ent_services)

        growth_services = [
            CloudServiceItem(category="Compute", service_name="Google Cloud Run", tier_spec=f"2-10 container instances ({fp.recommended_vcpu} vCPU, {fp.recommended_memory_mb}MB RAM)", purpose="Serverless auto-scaling microservices", monthly_cost_usd=45.0),
            db_growth,
            CloudServiceItem(category="Storage & CDN", service_name="Cloud Storage + Artifact Registry", tier_spec="Regional Storage + Private Registry", purpose="Container images and file storage", monthly_cost_usd=15.0),
        ]
        growth_total = sum(s.monthly_cost_usd for s in growth_services)

        budget_services = [
            CloudServiceItem(category="Compute", service_name="Google Cloud Run", tier_spec=f"0.5 vCPU, {fp.recommended_memory_mb}MB RAM (Min instances: 0)", purpose="Pay-per-request container execution", monthly_cost_usd=8.0),
            db_budget,
        ]
        budget_total = sum(s.monthly_cost_usd for s in budget_services)

        return {
            "enterprise": ArchitectureOption(
                cloud_provider="gcp",
                tier_name="enterprise",
                title="Tier 1: Maximum Scaling & High Availability (Enterprise)",
                badge="🛡️ 99.99% SLA • GKE Autopilot • Cloud SQL HA • Cloud Armor",
                estimated_monthly_cost_min=ent_total,
                estimated_monthly_cost_max=ent_total * 1.35,
                max_concurrent_users="50,000+ req/sec",
                sla="99.99%",
                rto_rpo="RTO < 2 mins | RPO < 30 secs",
                summary=f"Google Kubernetes Engine (GKE) Autopilot configured for {fp.primary_language} with {db_ent.service_name} and Cloud Armor WAF.",
                services=ent_services,
                mermaid_diagram=f"""flowchart TD
    GCLB["Cloud Armor + Global Load Balancer"] --> GKE["GKE Autopilot"]
    GKE --> BE["{fp.project_name} Backend Pods"]
    BE --> DB[("{db_ent.service_name}")]
""",
                pros=["Google's global Anycast network", "GKE Autopilot eliminates master and node maintenance"],
                cons=["Higher baseline cost"],
                best_for="Global web applications, AI/ML-heavy backends, and data-intensive platforms"
            ),
            "growth": ArchitectureOption(
                cloud_provider="gcp",
                tier_name="growth",
                title="Tier 2: Growth & Balanced Mid-Scale (Recommended)",
                badge="⚡ 99.9% SLA • Cloud Run (Serverless) • Managed DB • Cloud CDN",
                estimated_monthly_cost_min=growth_total,
                estimated_monthly_cost_max=growth_total * 1.3,
                max_concurrent_users="5,000 - 20,000 req/sec",
                sla="99.9%",
                rto_rpo="RTO < 10 mins | RPO < 5 mins",
                summary=f"Google Cloud Run fully managed serverless containers with {db_growth.service_name} and Cloud Storage.",
                services=growth_services,
                mermaid_diagram=f"""flowchart TD
    CR["Google Cloud Run"] --> DB[("{db_growth.service_name}")]
    CR --> GCS[("Google Cloud Storage")]
""",
                pros=["Lightning fast scale-up speed with Cloud Run", "Zero server patching or cluster upkeep"],
                cons=["Single-region deployment by default"],
                best_for="Modern full-stack web applications and API microservices"
            ),
            "budget": ArchitectureOption(
                cloud_provider="gcp",
                tier_name="budget",
                title="Tier 3: Maximum Cost-Optimized 3-Tier (Budget)",
                badge="💰 99.5% SLA • Cloud Run (Scale-to-Zero) • Low Cost DB",
                estimated_monthly_cost_min=budget_total,
                estimated_monthly_cost_max=budget_total * 1.25,
                max_concurrent_users="500 - 3,000 req/sec",
                sla="99.5%",
                rto_rpo="RTO < 30 mins | RPO < 1 hour",
                summary=f"Cloud Run with scale-to-zero configuration and low-cost {db_budget.service_name}.",
                services=budget_services,
                mermaid_diagram=f"""flowchart TD
    CR["Cloud Run (Scale to 0)"] --> DB[("{db_budget.service_name}")]
""",
                pros=["Extremely economical", "Generous GCP free tier"],
                cons=["Limited burst RAM"],
                best_for="MVPs, prototypes, side projects, and student developers"
            )
        }

    # -------------------------------------------------------------------------
    # OCI & K8s Dynamic Architecture Options
    # -------------------------------------------------------------------------
    def _build_oci_options(self, fp: CodebaseFingerprint) -> Dict[str, ArchitectureOption]:
        db_ent = self._resolve_db_selection(fp, "oci", "enterprise")
        db_growth = self._resolve_db_selection(fp, "oci", "growth")
        db_budget = self._resolve_db_selection(fp, "oci", "budget")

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
                summary=f"Oracle Container Engine for Kubernetes (OKE) with {db_ent.service_name} and OCI Load Balancing.",
                services=[
                    CloudServiceItem(category="Compute", service_name="Oracle OKE (Kubernetes)", tier_spec="3x E4.Flex (4 OCPU, 32GB RAM)", purpose="High-performance container compute", monthly_cost_usd=140.0),
                    db_ent,
                ],
                mermaid_diagram=f"""flowchart TD
    LB["OCI Load Balancer"] --> OKE["Oracle OKE Kubernetes"]
    OKE --> DB[("{db_ent.service_name}")]
""",
                pros=["Unbeatable compute-to-price performance on OCI E4/Ampere", "Zero-management Autonomous Database"],
                cons=["Smaller third-party ecosystem compared to AWS/Azure"],
                best_for="High-compute enterprise workloads, database heavy apps, and FinTech"
            ),
            "growth": ArchitectureOption(
                cloud_provider="oci",
                tier_name="growth",
                title="Tier 2: Growth & Balanced Mid-Scale (Recommended)",
                badge="⚡ 99.9% SLA • OCI Container Instances • Managed Database",
                estimated_monthly_cost_min=60.0,
                estimated_monthly_cost_max=130.0,
                max_concurrent_users="5,000 - 20,000 req/sec",
                sla="99.9%",
                rto_rpo="RTO < 10 mins | RPO < 5 mins",
                summary=f"OCI Container Instances (Serverless) with {db_growth.service_name} and Object Storage.",
                services=[
                    CloudServiceItem(category="Compute", service_name="OCI Container Instances", tier_spec="2x Instances (2 OCPU, 8GB RAM)", purpose="Serverless container hosting", monthly_cost_usd=35.0),
                    db_growth,
                ],
                mermaid_diagram=f"""flowchart TD
    LB["OCI Load Balancer"] --> CI["OCI Container Instances"] --> DB[("{db_growth.service_name}")]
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
                summary=f"Leveraging OCI's industry-leading Always Free tier: 4 OCPU, 24GB RAM ARM compute + {db_budget.service_name}.",
                services=[
                    CloudServiceItem(category="Compute", service_name="OCI Ampere A1 Compute", tier_spec="4 OCPU, 24GB RAM (Always Free Eligible)", purpose="Powerful container host", monthly_cost_usd=0.0),
                    db_budget,
                ],
                mermaid_diagram=f"""flowchart TD
    A1["OCI Ampere A1 (24GB RAM Free)"] --> DB[("{db_budget.service_name}")]
""",
                pros=["Literally $0.00 / month on eligible free tier", "Generous 24GB RAM allowance"],
                cons=["ARM64 architecture requires multi-arch docker builds"],
                best_for="Bootstrapped founders, students, and zero-budget productions"
            )
        }

    def _build_k8s_options(self, fp: CodebaseFingerprint) -> Dict[str, ArchitectureOption]:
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
                summary=f"Production-grade cloud-agnostic Kubernetes manifest suite tailored for {fp.primary_language} with HPA autoscaling, Ingress Nginx, PodDisruptionBudgets, and NetworkPolicies.",
                services=[
                    CloudServiceItem(category="Cluster", service_name="Kubernetes v1.30+", tier_spec="Multi-Master / Multi-Worker Cluster", purpose="Container orchestration", monthly_cost_usd=200.0),
                    CloudServiceItem(category="Ingress & TLS", service_name="Nginx Ingress + Cert-Manager", tier_spec="Let's Encrypt Automated SSL", purpose="Traffic routing & SSL", monthly_cost_usd=30.0),
                ],
                mermaid_diagram=f"""flowchart TD
    ING["Nginx Ingress (Cert-Manager TLS)"] --> FE["Frontend Service"]
    ING --> BE["Backend Service ({fp.project_name})"]
    BE --> DB[("StatefulSet / External DB")]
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
