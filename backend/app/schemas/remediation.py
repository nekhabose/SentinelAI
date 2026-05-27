from datetime import datetime
from pydantic import BaseModel
from app.models.remediation import ActionType, TriggerSource


class RemediationOut(BaseModel):
    id: str
    identity_id: str
    identity_name: str | None = None
    action_type: ActionType
    triggered_by: TriggerSource
    triggered_at: datetime
    triggered_by_user: str | None
    risk_score_at: float | None
    blast_radius_at: float | None
    notes: str | None
    rolled_back: bool
    rolled_back_at: datetime | None
    rolled_back_by: str | None
    is_reversible: bool

    model_config = {"from_attributes": True}


class RemediationCreate(BaseModel):
    action_type: ActionType
    notes: str | None = None
    triggered_by_user: str = "admin"


class RollbackRequest(BaseModel):
    rolled_back_by: str = "admin"
    notes: str | None = None
