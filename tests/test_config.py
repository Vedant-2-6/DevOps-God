import os
from core.config import Settings

def test_settings_default():
    settings = Settings()
    assert settings.latency_threshold_ms == 300.0
    assert settings.error_rate_threshold_percent == 2.0
    assert settings.policy_pass_score == 70

def test_settings_env_override(monkeypatch):
    monkeypatch.setenv("DEVOPS_GOD_LATENCY_THRESHOLD_MS", "500.0")
    monkeypatch.setenv("DEVOPS_GOD_POLICY_PASS_SCORE", "90")
    
    settings = Settings()
    assert settings.latency_threshold_ms == 500.0
    assert settings.policy_pass_score == 90
