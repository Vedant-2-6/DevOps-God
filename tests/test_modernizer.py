import pytest
from pathlib import Path
from core.modernizer.engine import DevOpsModernizer

def test_modernize_detects_root_dockerfile(tmp_path):
    dockerfile = "FROM python:3.12-slim\nWORKDIR /app\nCOPY . .\nRUN pip install -r requirements.txt\nCMD [\"python\", \"app.py\"]\n"
    (tmp_path / "Dockerfile").write_text(dockerfile)
    
    modernizer = DevOpsModernizer(root_dir=str(tmp_path), agent="none")
    report = modernizer.scan()
    
    assert report.optimizations_found > 0
    rule_ids = [item.rule_id for item in report.optimizations]
    assert "DOCKER-001" in rule_ids
    assert "DOCKER-003" in rule_ids
    assert "DOCKER-005" in rule_ids

def test_modernize_applies_fixes(tmp_path):
    dockerfile = "FROM python:3.12-slim\nWORKDIR /app\nCMD [\"python\", \"app.py\"]\n"
    (tmp_path / "Dockerfile").write_text(dockerfile)
    
    k8s_manifest = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: test-app
spec:
  template:
    spec:
      containers:
      - name: test-app
        image: test-app:latest
"""
    (tmp_path / "k8s-deploy.yaml").write_text(k8s_manifest)
    
    modernizer = DevOpsModernizer(root_dir=str(tmp_path), agent="none")
    result = modernizer.apply_fixes()
    
    assert result["success"] is True
    assert result["fixes_applied"] >= 2
    
    assert (tmp_path / ".dockerignore").exists()
    
    updated_dockerfile = (tmp_path / "Dockerfile").read_text()
    assert "USER nobody" in updated_dockerfile
    assert "ENV PYTHONUNBUFFERED=1" in updated_dockerfile
    
    updated_k8s = (tmp_path / "k8s-deploy.yaml").read_text()
    assert "resources:" in updated_k8s
    assert "limits:" in updated_k8s

def test_modernize_multiline_healthcheck_dockerfile(tmp_path):
    tagalong_dockerfile = """FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM node:20-alpine
WORKDIR /app
COPY backend/package*.json ./
RUN npm ci --omit=dev
COPY backend/src ./src
COPY --from=frontend-builder /app/frontend/dist ./frontend-dist

ENV NODE_ENV=production
ENV PORT=5000
EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \\
  CMD node -e "const http=require('http');http.get('http://localhost:5000/api/users',(r)=>{process.exit(r.statusCode<500?0:1)}).on('error',()=>process.exit(1))"

CMD ["node", "src/app.js"]
"""
    (tmp_path / "Dockerfile").write_text(tagalong_dockerfile)

    modernizer = DevOpsModernizer(root_dir=str(tmp_path), agent="none")
    result = modernizer.apply_fixes()

    assert result["success"] is True
    updated = (tmp_path / "Dockerfile").read_text()
    
    assert "HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \\\n  CMD node" in updated
    assert "USER node\nCMD [\"node\", \"src/app.js\"]" in updated

def test_modernize_multi_stack_frameworks(tmp_path):
    # 1. Nginx Frontend Dockerfile
    nginx_df = "FROM node:20-alpine AS build\nRUN npm build\nFROM nginx:alpine\nCOPY --from=build /dist /usr/share/nginx/html\nCMD [\"nginx\", \"-g\", \"daemon off;\"]\n"
    (tmp_path / "Dockerfile.frontend").write_text(nginx_df)

    # 2. .NET Backend Dockerfile
    dotnet_df = "FROM mcr.microsoft.com/dotnet/aspnet:8.0\nWORKDIR /app\nCOPY . .\nENTRYPOINT [\"dotnet\", \"App.dll\"]\n"
    (tmp_path / "Dockerfile.dotnet").write_text(dotnet_df)

    # 3. PHP Dockerfile
    php_df = "FROM php:8.3-apache\nCOPY . /var/www/html/\nCMD [\"apache2-foreground\"]\n"
    (tmp_path / "Dockerfile.php").write_text(php_df)

    modernizer = DevOpsModernizer(root_dir=str(tmp_path), agent="none")
    result = modernizer.apply_fixes()
    assert result["success"] is True

    # Check Nginx -> USER nginx
    nginx_updated = (tmp_path / "Dockerfile.frontend").read_text()
    assert "USER nginx" in nginx_updated

    # Check .NET -> USER app
    dotnet_updated = (tmp_path / "Dockerfile.dotnet").read_text()
    assert "USER app" in dotnet_updated

    # Check PHP -> USER www-data
    php_updated = (tmp_path / "Dockerfile.php").read_text()
    assert "USER www-data" in php_updated

def test_modernize_nightmare_dockerfile(tmp_path):
    nightmare = """FROM ubuntu:latest

RUN apt-get update
RUN apt-get install -y curl git python3 make gcc g++ wget
RUN apt-get install -y nodejs npm

WORKDIR /app

COPY . .

RUN npm install
RUN chmod -R 777 /app

EXPOSE 5000

USER root

CMD node src/app.js
"""
    (tmp_path / "Dockerfile").write_text(nightmare)

    modernizer = DevOpsModernizer(root_dir=str(tmp_path), agent="none")
    result = modernizer.apply_fixes()
    assert result["success"] is True

    updated = (tmp_path / "Dockerfile").read_text()
    
    # 1. Verify converted to node:20-alpine
    assert "FROM node:20-alpine" in updated
    # 2. Verify bloated apt-get lines stripped
    assert "apt-get install" not in updated
    # 3. Verify layer cache reordering
    assert "COPY package*.json ./" in updated
    assert "RUN npm ci --only=production" in updated
    # 4. Verify dangerous permissions & root stripped
    assert "chmod -R 777" not in updated
    assert "USER root" not in updated
    assert "USER node" in updated
    # 5. Verify JSON exec CMD
    assert 'CMD ["node", "src/app.js"]' in updated
    # 6. Verify production ENV
    assert "ENV NODE_ENV=production" in updated

def test_modernize_multi_directory_dockerignore(tmp_path):
    backend_dir = tmp_path / "backend"
    backend_dir.mkdir(parents=True, exist_ok=True)
    frontend_dir = tmp_path / "frontend"
    frontend_dir.mkdir(parents=True, exist_ok=True)

    (backend_dir / "Dockerfile").write_text("FROM node:20-alpine\nCMD [\"node\", \"index.js\"]\n")
    (frontend_dir / "Dockerfile").write_text("FROM nginx:alpine\nCMD [\"nginx\", \"-g\", \"daemon off;\"]\n")

    modernizer = DevOpsModernizer(root_dir=str(tmp_path), agent="none")
    report = modernizer.scan()

    di_items = [i for i in report.optimizations if i.rule_id == "DOCKER-005"]
    assert len(di_items) >= 3

    res = modernizer.apply_fixes()
    assert res["success"] is True

    # Verify .dockerignore exists in all 3 locations
    assert (tmp_path / ".dockerignore").exists()
    assert (backend_dir / ".dockerignore").exists()
    assert (frontend_dir / ".dockerignore").exists()
    assert "uploads/" in (backend_dir / ".dockerignore").read_text()

def test_modernize_dockerfile_suffix_subservice_dockerignore(tmp_path):
    backend_dir = tmp_path / "backend"
    backend_dir.mkdir(parents=True, exist_ok=True)
    (backend_dir / "package.json").write_text('{"name": "backend"}')

    # Dockerfile at root targeting backend
    (tmp_path / "Dockerfile.backend").write_text("FROM node:20-alpine\nCMD [\"node\", \"index.js\"]\n")

    modernizer = DevOpsModernizer(root_dir=str(tmp_path), agent="none")
    report = modernizer.scan()

    res = modernizer.apply_fixes()
    assert res["success"] is True

    # Both root AND backend/ must have .dockerignore
    assert (tmp_path / ".dockerignore").exists()
    assert (backend_dir / ".dockerignore").exists()
    assert "uploads/" in (backend_dir / ".dockerignore").read_text()
