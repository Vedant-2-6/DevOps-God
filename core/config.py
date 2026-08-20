from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Core Toggles
    live_mode: bool = False
    
    # Thresholds
    latency_threshold_ms: float = 300.0
    error_rate_threshold_percent: float = 2.0
    auto_approve_confidence: float = 0.8
    policy_pass_score: int = 70
    
    # Audit Logging
    audit_log_path: str = "devops_god_audit.log"
    log_level: str = "INFO"

    # AI / LLM Configuration
    llm_api_key: str = ""
    llm_model: str = "gemini-2.5-pro"

    model_config = SettingsConfigDict(env_prefix="DEVOPS_GOD_", env_file=".env", extra="ignore")

settings = Settings()
