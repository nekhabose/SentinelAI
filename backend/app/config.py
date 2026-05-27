from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "AI Identity Risk Agent"
    app_version: str = "1.0.0"
    debug: bool = True

    database_url: str = "sqlite:///./identity_risk.db"
    test_database_url: str = "sqlite:///./test_identity_risk.db"

    # Risk score thresholds
    risk_critical_threshold: float = 80.0
    risk_high_threshold: float = 60.0
    risk_medium_threshold: float = 40.0

    # Enforcement thresholds
    auto_suspend_threshold: float = 85.0
    human_approval_blast_radius: float = 80.0
    auto_reduce_permissions_threshold: float = 70.0
    alert_only_threshold: float = 50.0

    # Staleness thresholds (days)
    staleness_warning_days: int = 60
    staleness_critical_days: int = 90
    credential_age_warning_days: int = 90

    # Risk score weights (must sum to 1.0)
    weight_permission: float = 0.30
    weight_behavioral: float = 0.30
    weight_staleness: float = 0.20
    weight_association: float = 0.10
    weight_ai_specific: float = 0.10

    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
