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

def test_architecture_generator_materializes_docs_and_k8s(tmp_path):
    planner = ArchitecturePlanner()
    plan = planner.plan(project_name="tagalong", cloud_provider="aws")
    growth_opt = plan.options["growth"]

    generator = ArchitectureGenerator()
    report = generator.generate(str(tmp_path), growth_opt, project_name="tagalong")

    assert report.total_monthly_cost > 0
    assert (tmp_path / "godops-docs" / "ARCHITECTURE_REPORT.md").exists()

    report_md = (tmp_path / "godops-docs" / "ARCHITECTURE_REPORT.md").read_text(encoding="utf-8")
    assert "TagAlong" in report_md or "tagalong" in report_md
    assert "Bill of Materials" in report_md
    assert "Mermaid" in report_md or "```mermaid" in report_md

    # Verify CNCF K8s Manifests generated
    assert (tmp_path / "k8s" / "backend-deployment.yaml").exists()
    assert (tmp_path / "k8s" / "pdb.yaml").exists()
    assert (tmp_path / "k8s" / "network-policy.yaml").exists()
    assert (tmp_path / "k8s" / "hpa.yaml").exists()

    # Verify Observability
    assert (tmp_path / "observability" / "prometheus-alerts.yaml").exists()
    assert (tmp_path / "observability" / "grafana-golden-signals.json").exists()

def test_architecture_generator_azure_modular_terraform(tmp_path):
    planner = ArchitecturePlanner()
    plan = planner.plan(project_name="tagalong-az", cloud_provider="azure")
    ent_opt = plan.options["enterprise"]

    generator = ArchitectureGenerator()
    generator.generate(str(tmp_path), ent_opt, project_name="tagalong-az")

    assert (tmp_path / "terraform" / "modules" / "resource-group" / "main.tf").exists()
    assert (tmp_path / "terraform" / "modules" / "app-service" / "main.tf").exists()
    assert (tmp_path / "terraform" / "env" / "dev" / "main.tf").exists()
    assert (tmp_path / "godops-docs" / "ARCHITECTURE_REPORT.md").exists()
