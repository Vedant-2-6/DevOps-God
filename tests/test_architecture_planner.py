import pytest
from pathlib import Path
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
