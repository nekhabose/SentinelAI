import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Float, Boolean, JSON, Text, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from enum import Enum as PyEnum
from app.database import Base


class ActionType(str, PyEnum):
    alert = "alert"
    reduce_permissions = "reduce_permissions"
    quarantine = "quarantine"
    suspend = "suspend"
    revoke = "revoke"


class TriggerSource(str, PyEnum):
    auto = "auto"
    human = "human"


class RemediationLog(Base):
    __tablename__ = "remediation_log"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    identity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("identities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action_type: Mapped[ActionType] = mapped_column(Enum(ActionType), nullable=False)
    triggered_by: Mapped[TriggerSource] = mapped_column(
        Enum(TriggerSource), default=TriggerSource.human, nullable=False
    )
    triggered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    triggered_by_user: Mapped[str | None] = mapped_column(String(255))

    risk_score_at: Mapped[float | None] = mapped_column(Float)
    blast_radius_at: Mapped[float | None] = mapped_column(Float)
    changed_permissions: Mapped[dict] = mapped_column(JSON, default=dict)
    notes: Mapped[str | None] = mapped_column(Text)

    rolled_back: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rolled_back_at: Mapped[datetime | None] = mapped_column(DateTime)
    rolled_back_by: Mapped[str | None] = mapped_column(String(255))

    identity: Mapped["Identity"] = relationship("Identity", back_populates="remediations")  # noqa: F821

    @property
    def is_reversible(self) -> bool:
        return self.action_type in (ActionType.suspend, ActionType.quarantine, ActionType.reduce_permissions)
