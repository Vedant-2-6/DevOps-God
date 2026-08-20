import os
import shutil
from pathlib import Path
from pydantic import BaseModel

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

    def generate(self, project_name: str, output_dir: str = ".", allow_existing: bool = False) -> ScaffoldResult:
        try:
            if project_name in (".", ""):
                target = Path(output_dir)
                project_name = target.resolve().name
                allow_existing = True
            else:
                target = Path(output_dir) / project_name

            if target.exists() and not allow_existing:
                return ScaffoldResult(project_name=project_name, target_dir=str(target), files_created=0, success=False, error="Directory already exists")

            target.mkdir(parents=True, exist_ok=True)
            files_created = 0
            preserved_existing = False

            # 1. Source code layout (preserve if existing)
            src_dir = target / "src"
            if not src_dir.exists() and not (target / "main.py").exists() and not (target / "app.py").exists():
                src_dir.mkdir(exist_ok=True)
                (src_dir / "main.py").write_text('print("Hello from DevOps-God Scaffolding!")\n')
                files_created += 1
            else:
                preserved_existing = True

            # 2. Dockerfile (preserve if existing - NEVER overwrite user Dockerfile!)
            dockerfile_path = target / "Dockerfile"
            if not dockerfile_path.exists():
                dockerfile = """FROM python:3.12-slim AS builder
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
                dockerfile_path.write_text(dockerfile)
                files_created += 1
            else:
                preserved_existing = True

            # 3. K8s Manifests (Deployment, Service, HPA)
            k8s_dir = target / "k8s"
            k8s_dir.mkdir(exist_ok=True)
            
            # Detect port
            port = "5000"
            if (target / "package.json").exists():
                port = "5000"
            elif (target / "requirements.txt").exists() or (target / "pyproject.toml").exists():
                port = "8000"

            dep_path = k8s_dir / "deployment.yaml"
            if not dep_path.exists():
                deployment = f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {project_name}
  labels:
    app: {project_name}
spec:
  replicas: 3
  selector:
    matchLabels:
      app: {project_name}
  template:
    metadata:
      labels:
        app: {project_name}
    spec:
      securityContext:
        runAsNonRoot: true
      containers:
      - name: {project_name}
        image: {project_name}:latest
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
            path: /api/health
            port: {port}
          initialDelaySeconds: 15
          periodSeconds: 20
        readinessProbe:
          httpGet:
            path: /api/health
            port: {port}
          initialDelaySeconds: 5
          periodSeconds: 10
"""
                dep_path.write_text(deployment)
                files_created += 1

            svc_path = k8s_dir / "service.yaml"
            if not svc_path.exists():
                svc = f"""apiVersion: v1
kind: Service
metadata:
  name: {project_name}-svc
  labels:
    app: {project_name}
spec:
  type: ClusterIP
  selector:
    app: {project_name}
  ports:
  - port: {port}
    targetPort: {port}
    name: http
"""
                svc_path.write_text(svc)
                files_created += 1

            hpa_path = k8s_dir / "hpa.yaml"
            if not hpa_path.exists():
                hpa = f"""apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {project_name}-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {project_name}
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 80
"""
                hpa_path.write_text(hpa)
                files_created += 1

            # 4. Terraform IaC
            tf_dir = target / "terraform"
            tf_dir.mkdir(exist_ok=True)
            tf_path = tf_dir / "main.tf"
            if not tf_path.exists():
                tf_path.write_text('provider "aws" {\n  region = "us-east-1"\n}\n')
                files_created += 1

            # 5. CI/CD GitHub Actions
            wf_dir = target / ".github" / "workflows"
            wf_dir.mkdir(parents=True, exist_ok=True)
            wf_path = wf_dir / "ci.yml"
            if not wf_path.exists():
                workflow = """name: CI/CD
on: [push]
jobs:
  build-and-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run DevOps-God Audit
        run: godops audit
"""
                wf_path.write_text(workflow)
                files_created += 1

            # 6. .gitignore
            gi_path = target / ".gitignore"
            if not gi_path.exists():
                gi_path.write_text("__pycache__/\n*.pyc\n.env\n")
                files_created += 1

            # 7. requirements.txt (preserve if existing or if package.json/go.mod exists)
            req_path = target / "requirements.txt"
            if not req_path.exists() and not (target / "package.json").exists() and not (target / "go.mod").exists():
                req_path.write_text("pydantic==2.11.0\n")
                files_created += 1

            # 8. Observability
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
