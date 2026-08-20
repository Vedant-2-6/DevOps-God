import os
import shutil
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from core.scaffold import enterprise_templates


class ScaffoldResult(BaseModel):
    project_name: str
    target_dir: str
    files_created: int
    success: bool
    error: str = ""
    preserved_existing: bool = False


class ScaffoldGenerator:
    def __init__(self, template_dir: str = None):
        pass

    def generate(
        self,
        project_name: str = ".",
        output_dir: str = ".",
        allow_existing: bool = False,
        profile: str = "enterprise"
    ) -> ScaffoldResult:
        try:
            curr_dir = Path(output_dir).resolve()
            
            # Resolve target directory cleanly (prevent TagAlong/TagAlong nesting)
            if project_name in (".", ""):
                target = curr_dir
                project_name = curr_dir.name
                allow_existing = True
            elif (curr_dir / project_name).exists() and (allow_existing or curr_dir.name == project_name):
                target = curr_dir / project_name if (curr_dir / project_name).is_dir() and curr_dir.name != project_name else curr_dir
            elif curr_dir.name == project_name:
                target = curr_dir
            else:
                target = curr_dir / project_name

            if target.exists() and not allow_existing:
                return ScaffoldResult(project_name=project_name, target_dir=str(target), files_created=0, success=False, error="Directory already exists")

            target.mkdir(parents=True, exist_ok=True)
            files_created = 0
            preserved_existing = False

            # Detect stack / sub-services in target
            has_backend = (target / "backend").is_dir()
            has_frontend = (target / "frontend").is_dir()
            is_node = (target / "package.json").exists() or (target / "backend" / "package.json").exists()
            is_python = (target / "requirements.txt").exists() or (target / "pyproject.toml").exists()
            
            backend_port = "5000" if is_node else ("8000" if is_python else "8080")
            frontend_port = "80"

            # 1. Source code layout & Starter Dockerfile (only generate starter if completely empty or missing)
            if not any(target.glob("*")):
                src_dir = target / "src"
                src_dir.mkdir(exist_ok=True)
                (src_dir / "main.py").write_text('print("Hello from DevOps-God Scaffolding!")\n', encoding="utf-8")
                files_created += 1

            dockerfile_path = target / "Dockerfile"
            if not dockerfile_path.exists() and not (target / "backend" / "Dockerfile").exists() and not list(target.glob("Dockerfile.*")):
                starter_df = """FROM python:3.12-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY src/ ./src/
USER nobody
CMD ["python", "src/main.py"]
"""
                dockerfile_path.write_text(starter_df, encoding="utf-8")
                files_created += 1
            else:
                preserved_existing = True

            # Requirements / Gitignore for starter projects
            gi_path = target / ".gitignore"
            if not gi_path.exists():
                gi_path.write_text("__pycache__/\n*.pyc\n.env\nnode_modules/\n", encoding="utf-8")
                files_created += 1

            req_path = target / "requirements.txt"
            if not req_path.exists() and not (target / "package.json").exists() and not (target / "go.mod").exists():
                req_path.write_text("pydantic==2.11.0\n", encoding="utf-8")
                files_created += 1

            # 2. Kubernetes Manifests (Production Multi-Service / Microservice Topology)
            k8s_dir = target / "k8s"
            k8s_dir.mkdir(exist_ok=True)

            if has_backend or has_frontend:
                # Multi-Service Architecture (Backend API + Frontend SPA + Ingress)
                if has_backend:
                    files_created += self._write_k8s_service_deployment(k8s_dir, f"{project_name}-backend", backend_port, "/api/health")
                if has_frontend:
                    files_created += self._write_k8s_service_deployment(k8s_dir, f"{project_name}-frontend", frontend_port, "/")
                
                # Ingress Gateway Routing
                ing_path = k8s_dir / "ingress.yaml"
                if not ing_path.exists():
                    ing_content = f"""apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {project_name}-ingress
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  rules:
  - http:
      paths:
      - path: /api
        pathType: Prefix
        backend:
          service:
            name: {project_name}-backend-svc
            port:
              number: {backend_port}
      - path: /
        pathType: Prefix
        backend:
          service:
            name: {project_name}-frontend-svc
            port:
              number: {frontend_port}
"""
                    ing_path.write_text(ing_content, encoding="utf-8")
                    files_created += 1
            else:
                # Single Service Architecture
                files_created += self._write_k8s_service_deployment(k8s_dir, project_name, backend_port, "/api/health")

            # ConfigMap & Secret Template
            cm_path = k8s_dir / "configmap.yaml"
            if not cm_path.exists():
                cm_content = f"""apiVersion: v1
kind: ConfigMap
metadata:
  name: {project_name}-config
data:
  NODE_ENV: "production"
  PORT: "{backend_port}"
  LOG_LEVEL: "info"
"""
                cm_path.write_text(cm_content, encoding="utf-8")
                files_created += 1

            sec_path = k8s_dir / "secret.template.yaml"
            if not sec_path.exists():
                sec_content = f"""# Template for Kubernetes Secret (Populate securely via Vault or SealedSecrets)
apiVersion: v1
kind: Secret
metadata:
  name: {project_name}-secrets
type: Opaque
stringData:
  DATABASE_URL: "placeholder-do-not-commit-real-secrets"
  JWT_SECRET: "placeholder-token"
"""
                sec_path.write_text(sec_content, encoding="utf-8")
                files_created += 1

            # HPA (Horizontal Pod Autoscaler)
            hpa_path = k8s_dir / "hpa.yaml"
            if not hpa_path.exists():
                target_deploy = f"{project_name}-backend" if has_backend else project_name
                hpa_content = f"""apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {project_name}-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {target_deploy}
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
"""
                hpa_path.write_text(hpa_content, encoding="utf-8")
                files_created += 1

            # 3. Helm Chart Package (Multi-Environment Packaging)
            helm_dir = target / "helm" / project_name
            helm_templates = helm_dir / "templates"
            helm_templates.mkdir(parents=True, exist_ok=True)

            chart_yaml = helm_dir / "Chart.yaml"
            if not chart_yaml.exists():
                chart_yaml.write_text(f"""apiVersion: v2
name: {project_name}
description: Enterprise Cloud-Native Helm chart for {project_name}
type: application
version: 0.1.0
appVersion: "1.0.0"
""", encoding="utf-8")
                files_created += 1

            values_yaml = helm_dir / "values.yaml"
            if not values_yaml.exists():
                values_yaml.write_text(f"""replicaCount: 2
image:
  repository: {project_name}
  pullPolicy: IfNotPresent
  tag: "latest"
service:
  type: ClusterIP
  port: {backend_port}
resources:
  limits:
    cpu: 500m
    memory: 512Mi
  requests:
    cpu: 100m
    memory: 256Mi
autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 80
""", encoding="utf-8")
                files_created += 1

            # 4. Terraform IaC: Enterprise Modular (Discova Pattern) or Standard
            if profile in ("enterprise", "azure", "modular"):
                files_created += self._generate_enterprise_terraform(target, project_name)
                files_created += self._generate_enterprise_pipelines(target, project_name)
            else:
                files_created += self._generate_standard_terraform(target, project_name)

            # 5. Standard DevSecOps CI/CD Pipeline (.github/workflows/ci.yml)
            wf_dir = target / ".github" / "workflows"
            wf_dir.mkdir(parents=True, exist_ok=True)
            wf_ci = wf_dir / "ci.yml"
            if not wf_ci.exists():
                ci_content = """name: Enterprise DevSecOps CI/CD

on:
  push:
    branches: [ main, master ]
  pull_request:
    branches: [ main, master ]

jobs:
  security-and-compliance:
    name: Security Audit & SBOM
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Run DevOps-God Security Audit
        run: |
          pip install devops-god
          godops audit

  build-and-test:
    name: Build & Test
    runs-on: ubuntu-latest
    needs: security-and-compliance
    steps:
      - uses: actions/checkout@v4
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      - name: Build Container Images
        run: |
          docker build -t app:test .
"""
                wf_ci.write_text(ci_content, encoding="utf-8")
                files_created += 1

            # 6. Observability (Prometheus, OpenTelemetry & Grafana Dashboards)
            from core.observability.generator import ObservabilityGenerator
            obs = ObservabilityGenerator()
            files_created += obs.generate(project_name, target)

            return ScaffoldResult(
                project_name=project_name,
                target_dir=str(target),
                files_created=files_created,
                success=True,
                preserved_existing=preserved_existing
            )
        except Exception as e:
            return ScaffoldResult(project_name=project_name, target_dir=str(output_dir), files_created=0, success=False, error=str(e))

    def _generate_enterprise_terraform(self, target: Path, project_name: str) -> int:
        files = 0
        tf_dir = target / "terraform"
        modules_dir = tf_dir / "modules"
        env_dir = tf_dir / "env"

        # 1. Modules
        modules = {
            "resource-group": enterprise_templates.get_module_resource_group(),
            "acr": enterprise_templates.get_module_acr(),
            "key-vault": enterprise_templates.get_module_keyvault(),
            "app-service": enterprise_templates.get_module_app_service(),
            "static-web-app": enterprise_templates.get_module_static_web_app(),
        }

        for mod_name, files_dict in modules.items():
            mod_path = modules_dir / mod_name
            mod_path.mkdir(parents=True, exist_ok=True)
            for fname, fcontent in files_dict.items():
                dest = mod_path / fname
                if not dest.exists():
                    dest.write_text(fcontent, encoding="utf-8")
                    files += 1

        # 2. Environments (dev, uat, prod)
        for env in ["dev", "uat", "prod"]:
            e_path = env_dir / env
            e_path.mkdir(parents=True, exist_ok=True)
            env_files = enterprise_templates.get_env_terraform(env, project_name)
            for fname, fcontent in env_files.items():
                dest = e_path / fname
                if not dest.exists():
                    dest.write_text(fcontent, encoding="utf-8")
                    files += 1

        return files

    def _generate_enterprise_pipelines(self, target: Path, project_name: str) -> int:
        files = 0
        # 1. Azure Pipelines for Terraform & Backend
        azure_tf_pipe = target / "azure-pipelines-terraform.yml"
        if not azure_tf_pipe.exists():
            azure_tf_pipe.write_text(enterprise_templates.get_azure_pipelines_terraform(project_name), encoding="utf-8")
            files += 1

        azure_be_pipe = target / "azure-pipelines-backend.yml"
        if not azure_be_pipe.exists():
            azure_be_pipe.write_text(enterprise_templates.get_azure_pipelines_backend(project_name), encoding="utf-8")
            files += 1

        # 2. GitHub Actions Workflow for Frontend Azure Static Web App
        wf_dir = target / ".github" / "workflows"
        wf_dir.mkdir(parents=True, exist_ok=True)
        swa_wf = wf_dir / "deploy-azure-swa.yml"
        if not swa_wf.exists():
            swa_content = f"""name: Azure Static Web Apps Frontend CI/CD

on:
  push:
    branches: [ main, master ]
  pull_request:
    types: [opened, synchronize, reopened, closed]
    branches: [ main, master ]

jobs:
  build_and_deploy:
    if: github.event_name == 'push' || (github.event_name == 'pull_request' && github.event.action != 'closed')
    runs-on: ubuntu-latest
    name: Build and Deploy SWA
    steps:
      - uses: actions/checkout@v4
      - name: Build And Deploy to Azure Static Web App
        uses: Azure/static-web-apps-deploy@v1
        with:
          azure_static_web_apps_api_token: ${{{{ secrets.AZURE_STATIC_WEB_APPS_API_TOKEN_{project_name.upper().replace('-', '_')} }}}}
          action: "upload"
          app_location: "/frontend"
          api_location: ""
          output_location: "dist"
"""
            swa_wf.write_text(swa_content, encoding="utf-8")
            files += 1

        return files

    def _generate_standard_terraform(self, target: Path, project_name: str) -> int:
        files = 0
        tf_dir = target / "terraform"
        tf_dir.mkdir(exist_ok=True)

        tf_main = tf_dir / "main.tf"
        if not tf_main.exists():
            tf_content = f"""terraform {{
  required_version = ">= 1.5.0"
  required_providers {{
    aws = {{
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }}
  }}
}}

provider "aws" {{
  region = var.aws_region
}}

# Production ECR Container Registry
resource "aws_ecr_repository" "app_repo" {{
  name                 = "{project_name}"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {{
    scan_on_push = true
  }}
}}

# S3 Bucket with Mandatory Encryption at Rest
resource "aws_s3_bucket" "app_storage" {{
  bucket_prefix = "{project_name}-storage-"
}}

resource "aws_s3_bucket_server_side_encryption_configuration" "storage_crypto" {{
  bucket = aws_s3_bucket.app_storage.id
  rule {{
    apply_server_side_encryption_by_default {{
      sse_algorithm = "AES256"
    }}
  }}
}}
"""
            tf_main.write_text(tf_content, encoding="utf-8")
            files += 1

        tf_vars = tf_dir / "variables.tf"
        if not tf_vars.exists():
            tf_vars.write_text("""variable "aws_region" {
  type        = string
  default     = "us-east-1"
  description = "Target AWS deployment region"
}
""", encoding="utf-8")
            files += 1

        return files

    def _write_k8s_service_deployment(self, k8s_dir: Path, name: str, port: str, health_path: str) -> int:
        files = 0
        dep_file = k8s_dir / f"{name}-deployment.yaml" if "backend" in name or "frontend" in name else k8s_dir / "deployment.yaml"
        if not dep_file.exists():
            dep_file.write_text(f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
  labels:
    app: {name}
spec:
  replicas: 3
  selector:
    matchLabels:
      app: {name}
  template:
    metadata:
      labels:
        app: {name}
    spec:
      securityContext:
        runAsNonRoot: true
      containers:
      - name: {name}
        image: {name}:latest
        ports:
        - containerPort: {port}
          name: http
        resources:
          limits:
            memory: "512Mi"
            cpu: "500m"
          requests:
            memory: "256Mi"
            cpu: "100m"
        livenessProbe:
          httpGet:
            path: {health_path}
            port: {port}
          initialDelaySeconds: 15
          periodSeconds: 20
        readinessProbe:
          httpGet:
            path: {health_path}
            port: {port}
          initialDelaySeconds: 5
          periodSeconds: 10
""", encoding="utf-8")
            files += 1

        svc_file = k8s_dir / f"{name}-service.yaml" if "backend" in name or "frontend" in name else k8s_dir / "service.yaml"
        if not svc_file.exists():
            svc_file.write_text(f"""apiVersion: v1
kind: Service
metadata:
  name: {name}-svc
  labels:
    app: {name}
spec:
  type: ClusterIP
  selector:
    app: {name}
  ports:
  - port: {port}
    targetPort: {port}
    name: http
""", encoding="utf-8")
            files += 1

        return files
