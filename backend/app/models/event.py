import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Float, JSON, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from enum import Enum as PyEnum
from app.database import Base


class EventResult(str, PyEnum):
    success = "success"
    failure = "failure"
    denied = "denied"
    error = "error"


class BehaviorEvent(Base):
    __tablename__ = "behavior_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    identity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("identities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(255), nullable=False)
    resource: Mapped[str | None] = mapped_column(String(512))
    result: Mapped[EventResult] = mapped_column(
        Enum(EventResult), default=EventResult.success, nullable=False
    )
    source_ip: Mapped[str | None] = mapped_column(String(45))
    cloud_provider: Mapped[str | None] = mapped_column(String(50))
    region: Mapped[str | None] = mapped_column(String(50))
    anomaly_score: Mapped[float | None] = mapped_column(Float)
    context: Mapped[dict] = mapped_column(JSON, default=dict)

    identity: Mapped["Identity"] = relationship("Identity", back_populates="events")  # noqa: F821

    @property
    def is_anomalous(self) -> bool:
        return self.anomaly_score is not None and self.anomaly_score > 0.7

    @property
    def is_failed(self) -> bool:
        return self.result in (EventResult.failure, EventResult.denied, EventResult.error)
