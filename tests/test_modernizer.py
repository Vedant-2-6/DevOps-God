import pytest
from pathlib import Path
from core.modernizer.engine import DevOpsModernizer

def test_modernize_detects_root_dockerfile(tmp_path):
    # Setup basic unsafe Dockerfile
    dockerfile = "FROM python:3.12-slim\nWORKDIR /app\nCOPY . .\nRUN pip install -r requirements.txt\nCMD [\"python\", \"app.py\"]\n"
    (tmp_path / "Dockerfile").write_text(dockerfile)
    
    modernizer = DevOpsModernizer(root_dir=str(tmp_path))
    report = modernizer.scan()
    
    assert report.optimizations_found > 0
    rule_ids = [item.rule_id for item in report.optimizations]
    assert "DOCKER-001" in rule_ids  # Root user
    assert "DOCKER-003" in rule_ids  # Suboptimal cache order
    assert "DOCKER-005" in rule_ids  # Missing .dockerignore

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
    
    modernizer = DevOpsModernizer(root_dir=str(tmp_path))
    result = modernizer.apply_fixes()
    
    assert result["success"] is True
    assert result["fixes_applied"] >= 2
    
    # Verify .dockerignore was created
    assert (tmp_path / ".dockerignore").exists()
    
    # Verify non-root user was added to Dockerfile
    updated_dockerfile = (tmp_path / "Dockerfile").read_text()
    assert "USER nobody" in updated_dockerfile
    
    # Verify resource quotas were injected into K8s manifest
    updated_k8s = (tmp_path / "k8s-deploy.yaml").read_text()
    assert "resources:" in updated_k8s
    assert "limits:" in updated_k8s
