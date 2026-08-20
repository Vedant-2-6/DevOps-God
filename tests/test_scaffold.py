import pytest
import os
import shutil
from pathlib import Path
from core.scaffold.generator import ScaffoldGenerator

def test_scaffold_generator(tmp_path):
    generator = ScaffoldGenerator()
    result = generator.generate("test-service", str(tmp_path), profile="k8s")
    
    assert result.success is True
    assert result.files_created >= 9
    
    target_dir = tmp_path / "test-service"
    assert target_dir.exists()
    assert (target_dir / "src" / "main.py").exists()
    assert (target_dir / "Dockerfile").exists()
    assert (target_dir / "k8s" / "deployment.yaml").exists()
    assert (target_dir / "k8s" / "service.yaml").exists()
    assert (target_dir / "k8s" / "hpa.yaml").exists()
    assert (target_dir / "k8s" / "otel-collector.yaml").exists()
    assert (target_dir / "grafana" / "dashboard.json").exists()
    assert (target_dir / "terraform" / "main.tf").exists()
    assert (target_dir / ".github" / "workflows" / "ci.yml").exists()
    assert (target_dir / ".gitignore").exists()
    assert (target_dir / "requirements.txt").exists()
    
def test_scaffold_generator_duplicate(tmp_path):
    generator = ScaffoldGenerator()
    generator.generate("test-service", str(tmp_path))
    
    # Second time should fail without allow_existing
    result2 = generator.generate("test-service", str(tmp_path))
    assert result2.success is False
    assert result2.files_created == 0
    assert "Directory already exists" in result2.error

def test_scaffold_generator_with_existing_dockerfile(tmp_path):
    generator = ScaffoldGenerator()
    target_dir = tmp_path / "existing-service"
    target_dir.mkdir(parents=True)
    
    # User already has custom Dockerfile and app.py
    custom_dockerfile = "FROM golang:1.22\nCMD [\"echo\", \"custom golang\"]\n"
    (target_dir / "Dockerfile").write_text(custom_dockerfile)
    (target_dir / "main.go").write_text("package main\n")
    
    # Scaffold with allow_existing=True
    result = generator.generate("existing-service", str(tmp_path), allow_existing=True, profile="k8s")
    
    assert result.success is True
    assert result.preserved_existing is True
    # Verify custom Dockerfile was NOT overwritten
    assert (target_dir / "Dockerfile").read_text() == custom_dockerfile
    # Verify Kubernetes and CI/CD were generated
    assert (target_dir / "k8s" / "deployment.yaml").exists()
    assert (target_dir / ".github" / "workflows" / "ci.yml").exists()
    assert (target_dir / "terraform" / "main.tf").exists()

def test_scaffold_generator_enterprise_profile(tmp_path):
    generator = ScaffoldGenerator()
    result = generator.generate("tagalong-enterprise", str(tmp_path), profile="enterprise")

    assert result.success is True
    target = tmp_path / "tagalong-enterprise"

    # 1. Modular Terraform
    assert (target / "terraform" / "modules" / "resource-group" / "main.tf").exists()
    assert (target / "terraform" / "modules" / "acr" / "main.tf").exists()
    assert (target / "terraform" / "modules" / "key-vault" / "main.tf").exists()
    assert (target / "terraform" / "modules" / "app-service" / "main.tf").exists()
    assert (target / "terraform" / "modules" / "static-web-app" / "main.tf").exists()

    # 2. Environments
    assert (target / "terraform" / "env" / "dev" / "main.tf").exists()
    assert (target / "terraform" / "env" / "dev" / "terraform.tfvars").exists()
    assert (target / "terraform" / "env" / "uat" / "main.tf").exists()
    assert (target / "terraform" / "env" / "prod" / "main.tf").exists()

    # 3. Azure DevOps Pipelines & SWA GitHub Action
    assert (target / "azure-pipelines-terraform.yml").exists()
    assert "tfsec" in (target / "azure-pipelines-terraform.yml").read_text(encoding="utf-8")
    assert (target / "azure-pipelines-backend.yml").exists()
    assert "KV_REFRESH" in (target / "azure-pipelines-backend.yml").read_text(encoding="utf-8")
    assert (target / ".github" / "workflows" / "deploy-azure-swa.yml").exists()
