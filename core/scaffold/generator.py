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

class ScaffoldGenerator:
    def __init__(self, template_dir: str = None):
        # In a real tool this might point to a bundled tarball or remote git repo
        # We will dynamically generate the boilerplate to avoid needing external templates
        pass

    def generate(self, project_name: str, output_dir: str = ".") -> ScaffoldResult:
        try:
            target = Path(output_dir) / project_name
            if target.exists():
                return ScaffoldResult(project_name=project_name, target_dir=str(target), files_created=0, success=False, error="Directory already exists")

            target.mkdir(parents=True)
            files_created = 0

            # 1. Source code layout
            (target / "src").mkdir()
            (target / "src" / "main.py").write_text('print("Hello from DevOps-God Scaffolding!")\n')
            files_created += 1

            # 2. Dockerfile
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
            (target / "Dockerfile").write_text(dockerfile)
            files_created += 1

            # 3. K8s Manifests (Helm/Kustomize equivalent)
            (target / "k8s").mkdir()
            deployment = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: {project_name}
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
        resources:
          limits:
            memory: "512Mi"
            cpu: "500m"
          requests:
            memory: "256Mi"
            cpu: "100m"
""".format(project_name=project_name)
            (target / "k8s" / "deployment.yaml").write_text(deployment)
            files_created += 1

            # 4. Terraform IaC
            (target / "terraform").mkdir()
            (target / "terraform" / "main.tf").write_text('provider "aws" {\n  region = "us-east-1"\n}\n')
            files_created += 1

            # 5. CI/CD GitHub Actions
            (target / ".github" / "workflows").mkdir(parents=True)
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
            (target / ".github" / "workflows" / "ci.yml").write_text(workflow)
            files_created += 1

            # 6. .gitignore
            (target / ".gitignore").write_text("__pycache__/\n*.pyc\n.env\n")
            files_created += 1

            # 7. requirements.txt
            (target / "requirements.txt").write_text("pydantic==2.11.0\n")
            files_created += 1

            # 8. Observability
            from core.observability.generator import ObservabilityGenerator
            obs = ObservabilityGenerator()
            files_created += obs.generate(project_name, target)

            return ScaffoldResult(project_name=project_name, target_dir=str(target), files_created=files_created, success=True)
        except Exception as e:
            return ScaffoldResult(project_name=project_name, target_dir=str(output_dir), files_created=0, success=False, error=str(e))
