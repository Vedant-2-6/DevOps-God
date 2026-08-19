import pytest
from core.migration.planner import MigrationPlanner

def test_migration_planner_same_cloud(tmp_path):
    planner = MigrationPlanner()
    plan = planner.plan("aws:us-east-1", "aws:us-west-2", "myapp", tmp_path)
    
    assert plan.complexity == "LOW"
    assert "myapp_migration.md" in plan.runbook_path
    
    with open(plan.runbook_path, "r") as f:
        content = f.read()
        assert "aws:us-east-1 -> aws:us-west-2" in content
        
def test_migration_planner_cross_cloud(tmp_path):
    planner = MigrationPlanner()
    plan = planner.plan("aws:us-east-1", "azure:eastus", "myapp", tmp_path)
    
    assert plan.complexity == "HIGH"
    assert plan.estimated_downtime_minutes == 60
    
    with open(plan.runbook_path, "r") as f:
        content = f.read()
        assert "azure:eastus" in content
