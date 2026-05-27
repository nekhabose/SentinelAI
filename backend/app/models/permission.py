import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, Integer, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from enum import Enum as PyEnum
from app.database import Base


class PermissionEffect(str, PyEnum):
    allow = "allow"
    deny = "deny"


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    identity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("identities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resource: Mapped[str] = mapped_column(String(512), nullable=False)
    action: Mapped[str] = mapped_column(String(255), nullable=False)
    effect: Mapped[PermissionEffect] = mapped_column(
        Enum(PermissionEffect), default=PermissionEffect.allow, nullable=False
    )
    resource_type: Mapped[str | None] = mapped_column(String(100))
    sensitivity: Mapped[str] = mapped_column(String(50), default="low")  # low, medium, high, critical

    granted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    granted_by: Mapped[str | None] = mapped_column(String(255))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime)
    use_count_90d: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_stale: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_wildcard: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    identity: Mapped["Identity"] = relationship("Identity", back_populates="permissions")  # noqa: F821

    @property
    def is_admin(self) -> bool:
        return "*" in self.action or "admin" in self.action.lower() or "FullAccess" in self.action

    @property
    def risk_weight(self) -> float:
        base = 1.0
        if self.is_wildcard or self.is_admin:
            base *= 3.0
        sensitivity_map = {"critical": 3.0, "high": 2.0, "medium": 1.5, "low": 1.0}
        base *= sensitivity_map.get(self.sensitivity, 1.0)
        if self.is_stale:
            base *= 1.5
        return base
