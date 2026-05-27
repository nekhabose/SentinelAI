from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from typing import Any
from app.models.identity import IdentityType, IdentitySource, IdentityStatus


class IdentityOut(BaseModel):
    id: str
    name: str
    display_name: str
    type: IdentityType
    source: IdentitySource
    status: IdentityStatus
    risk_score: float
    risk_level: str
    permission_score: float
    behavioral_score: float
    staleness_score: float
    association_score: float
    ai_specific_score: float
    risk_explanation: str | None
    tags: list[str]
    created_at: datetime
    last_active_at: datetime | None
    score_updated_at: datetime | None
    external_id: str | None
    ai_framework: str | None
    ai_allowed_tools: list[str] | None
    ai_prompt_hash: str | None
    extra_metadata: dict[str, Any]

    model_config = {"from_attributes": True}


class PermissionSummary(BaseModel):
    id: str
    resource: str
    action: str
    effect: str
    sensitivity: str
    is_stale: bool
    is_wildcard: bool
    last_used_at: datetime | None
    use_count_90d: int
    risk_weight: float

    model_config = {"from_attributes": True}


class IdentityDetail(IdentityOut):
    permissions: list[PermissionSummary] = []
    permission_count: int = 0
    stale_permission_count: int = 0
    wildcard_permission_count: int = 0
    blast_radius_score: float = 0.0
    recent_event_count: int = 0
    failed_event_count_24h: int = 0
    remediation_count: int = 0

    model_config = {"from_attributes": True}


class IdentityListResponse(BaseModel):
    items: list[IdentityOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class IdentityFilter(BaseModel):
    type: list[IdentityType] | None = None
    source: list[IdentitySource] | None = None
    status: list[IdentityStatus] | None = None
    risk_level: list[str] | None = None
    min_risk_score: float | None = Field(None, ge=0, le=100)
    max_risk_score: float | None = Field(None, ge=0, le=100)
    search: str | None = None
    tags: list[str] | None = None

    @field_validator("risk_level")
    @classmethod
    def validate_risk_level(cls, v):
        if v:
            valid = {"critical", "high", "medium", "low"}
            invalid = set(v) - valid
            if invalid:
                raise ValueError(f"Invalid risk levels: {invalid}")
        return v
