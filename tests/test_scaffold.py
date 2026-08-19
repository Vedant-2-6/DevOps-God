import pytest
import os
import shutil
from pathlib import Path
from core.scaffold.generator import ScaffoldGenerator

def test_scaffold_generator(tmp_path):
    generator = ScaffoldGenerator()
    result = generator.generate("test-service", str(tmp_path))
    
    assert result.success is True
    assert result.files_created == 9
    
    target_dir = tmp_path / "test-service"
    assert target_dir.exists()
    assert (target_dir / "src" / "main.py").exists()
    assert (target_dir / "Dockerfile").exists()
    assert (target_dir / "k8s" / "deployment.yaml").exists()
    assert (target_dir / "k8s" / "otel-collector.yaml").exists()
    assert (target_dir / "grafana" / "dashboard.json").exists()
    assert (target_dir / "terraform" / "main.tf").exists()
    assert (target_dir / ".github" / "workflows" / "ci.yml").exists()
    assert (target_dir / ".gitignore").exists()
    assert (target_dir / "requirements.txt").exists()
    
def test_scaffold_generator_duplicate(tmp_path):
    generator = ScaffoldGenerator()
    generator.generate("test-service", str(tmp_path))
    
    # Second time should fail
    result2 = generator.generate("test-service", str(tmp_path))
    assert result2.success is False
    assert result2.files_created == 0
    assert "Directory already exists" in result2.error
