import pytest
from pathlib import Path
from core.architecture.inspector import DeepCodebaseInspector
from core.architecture.planner import ArchitecturePlanner
from core.architecture.generator import ArchitectureGenerator

def test_architecture_planner_all_clouds():
    planner = ArchitecturePlanner()
    for cloud in ["aws", "azure", "gcp", "oci", "k8s"]:
        plan = planner.plan(project_name="tagalong-test", cloud_provider=cloud)
        assert plan.project_name == "tagalong-test"
        assert len(plan.options) == 3
        assert "enterprise" in plan.options
        assert "growth" in plan.options
        assert "budget" in plan.options

        # Verify Enterprise is highest SLA
        ent = plan.options["enterprise"]
        assert "99.99%" in ent.sla
        assert ent.estimated_monthly_cost_min > 0
        assert len(ent.services) > 0
        assert "flowchart" in ent.mermaid_diagram

        # Verify Budget is cheapest
        bud = plan.options["budget"]
        assert bud.estimated_monthly_cost_min < ent.estimated_monthly_cost_min

def test_deep_codebase_inspector_and_mongodb_tailoring(tmp_path):
    # Simulate TagAlong project layout
    pkg_json = """{
  "name": "tagalong-backend",
  "dependencies": {
    "express": "^5.1.0",
    "mongoose": "^8.14.3",
    "multer": "^1.4.5",
    "socket.io": "^4.8.1",
    "tesseract.js": "^6.0.1"
  }
}"""
    (tmp_path / "package.json").write_text(pkg_json)
    (tmp_path / "uploads").mkdir()

    inspector = DeepCodebaseInspector()
    fp = inspector.inspect(str(tmp_path))

    # 1. Verify Deep Inspection
    assert "mongodb" in fp.databases
    assert fp.has_file_uploads is True
    assert fp.has_websockets is True
    assert fp.is_heavy_compute is True
    assert fp.recommended_memory_mb >= 1024

    # 2. Verify Architecture Planner recommends DocumentDB / Cosmos MongoDB, NOT generic Postgres!
    planner = ArchitecturePlanner()
    aws_plan = planner.plan("tagalong", cloud_provider="aws", root_dir=str(tmp_path))
    growth_aws = aws_plan.options["growth"]
    
    # Must contain DocumentDB or MongoDB in services
    db_services = [s.service_name for s in growth_aws.services if "Database" in s.category]
    assert any("DocumentDB" in s or "MongoDB" in s for s in db_services)

    # Must contain S3 storage for uploads
    assert any("S3" in s.service_name for s in growth_aws.services)

    # Azure Plan must contain Cosmos DB MongoDB API
    azure_plan = planner.plan("tagalong", cloud_provider="azure", root_dir=str(tmp_path))
    growth_az = azure_plan.options["growth"]
    db_az_services = [s.service_name for s in growth_az.services if "Database" in s.category]
    assert any("Cosmos" in s or "MongoDB" in s for s in db_az_services)

def test_architecture_generator_materializes_distinct_aws_tiers(tmp_path):
    planner = ArchitecturePlanner()
    plan = planner.plan(project_name="tagalong-aws", cloud_provider="aws")
    
    # 1. Test AWS Enterprise (EKS + DocumentDB + Redis + S3 + ECR + CloudFront)
    ent_dir = tmp_path / "aws-ent"
    generator = ArchitectureGenerator()
    report = generator.generate(str(ent_dir), plan.options["enterprise"], project_name="tagalong-aws")
    
    assert (ent_dir / "terraform" / "modules" / "vpc" / "main.tf").exists()
    assert (ent_dir / "terraform" / "modules" / "eks" / "main.tf").exists()
    assert (ent_dir / "terraform" / "modules" / "database" / "main.tf").exists()
    assert (ent_dir / "terraform" / "modules" / "elasticache" / "main.tf").exists()
    assert (ent_dir / "terraform" / "modules" / "s3" / "main.tf").exists()
    assert (ent_dir / "terraform" / "modules" / "ecr" / "main.tf").exists()
    assert (ent_dir / "terraform" / "env" / "dev" / "main.tf").exists()
    assert (ent_dir / "terraform" / "env" / "prod" / "main.tf").exists()

    # 2. Test AWS Growth (ECS Fargate + ALB + RDS/DocDB)
    growth_dir = tmp_path / "aws-growth"
    generator.generate(str(growth_dir), plan.options["growth"], project_name="tagalong-aws")
    assert (growth_dir / "terraform" / "modules" / "alb" / "main.tf").exists()
    assert (growth_dir / "terraform" / "modules" / "ecs-fargate" / "main.tf").exists()

def test_architecture_generator_materializes_distinct_azure_tiers(tmp_path):
    planner = ArchitecturePlanner()
    plan = planner.plan(project_name="tagalong-az", cloud_provider="azure")

    # 1. Test Azure Enterprise (AKS + Cosmos Mongo + Redis + KeyVault + ACR + Storage)
    ent_dir = tmp_path / "az-ent"
    generator = ArchitectureGenerator()
    generator.generate(str(ent_dir), plan.options["enterprise"], project_name="tagalong-az")
    assert (ent_dir / "terraform" / "modules" / "aks" / "main.tf").exists()
    assert (ent_dir / "terraform" / "modules" / "database" / "main.tf").exists()
    assert (ent_dir / "terraform" / "modules" / "redis" / "main.tf").exists()
    assert (ent_dir / "terraform" / "modules" / "key-vault" / "main.tf").exists()
    assert (ent_dir / "terraform" / "modules" / "blob-storage" / "main.tf").exists()

    # 2. Test Azure Budget (Container Apps + Free SWA)
    budget_dir = tmp_path / "az-budget"
    generator.generate(str(budget_dir), plan.options["budget"], project_name="tagalong-az")
    assert (budget_dir / "terraform" / "modules" / "container-apps" / "main.tf").exists()
    assert (budget_dir / "terraform" / "modules" / "static-web-app" / "main.tf").exists()
    assert not (budget_dir / "terraform" / "modules" / "aks").exists()
