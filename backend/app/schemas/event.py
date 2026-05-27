from datetime import datetime
from pydantic import BaseModel
from app.models.event import EventResult


class BehaviorEventOut(BaseModel):
    id: str
    identity_id: str
    timestamp: datetime
    event_type: str
    action: str
    resource: str | None
    result: EventResult
    source_ip: str | None
    cloud_provider: str | None
    region: str | None
    anomaly_score: float | None
    is_anomalous: bool
    is_failed: bool
    context: dict

    model_config = {"from_attributes": True}


class EventListResponse(BaseModel):
    items: list[BehaviorEventOut]
    total: int
    page: int
    page_size: int
