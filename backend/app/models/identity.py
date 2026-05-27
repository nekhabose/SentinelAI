import uuid
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import String, Float, DateTime, Boolean, JSON, Enum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class IdentityType(str, PyEnum):
    human = "human"
    service_account = "service_account"
    api_key = "api_key"
    ai_agent = "ai_agent"
    oauth_client = "oauth_client"
    bot = "bot"


class IdentitySource(str, PyEnum):
    aws_iam = "aws_iam"
    azure_ad = "azure_ad"
    gcp_iam = "gcp_iam"
    okta = "okta"
    github = "github"
    custom = "custom"


class IdentityStatus(str, PyEnum):
    active = "active"
    suspended = "suspended"
    revoked = "revoked"
    pending_review = "pending_review"
    ephemeral = "ephemeral"


class Identity(Base):
    __tablename__ = "identities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[IdentityType] = mapped_column(Enum(IdentityType), nullable=False, index=True)
    source: Mapped[IdentitySource] = mapped_column(Enum(IdentitySource), nullable=False, index=True)
    external_id: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[IdentityStatus] = mapped_column(
        Enum(IdentityStatus), default=IdentityStatus.active, nullable=False, index=True
    )
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False, index=True)
    permission_score: Mapped[float] = mapped_column(Float, default=0.0)
    behavioral_score: Mapped[float] = mapped_column(Float, default=0.0)
    staleness_score: Mapped[float] = mapped_column(Float, default=0.0)
    association_score: Mapped[float] = mapped_column(Float, default=0.0)
    ai_specific_score: Mapped[float] = mapped_column(Float, default=0.0)
    risk_explanation: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime)
    score_updated_at: Mapped[datetime | None] = mapped_column(DateTime)

    tags: Mapped[list] = mapped_column(JSON, default=list)
    extra_metadata: Mapped[dict] = mapped_column(JSON, default=dict)

    # AI agent specific fields
    ai_framework: Mapped[str | None] = mapped_column(String(100))
    ai_allowed_tools: Mapped[list | None] = mapped_column(JSON)
    ai_prompt_hash: Mapped[str | None] = mapped_column(String(64))
    ai_token_budget: Mapped[int | None] = mapped_column()

    permissions: Mapped[list["Permission"]] = relationship(  # noqa: F821
        "Permission", back_populates="identity", cascade="all, delete-orphan"
    )
    events: Mapped[list["BehaviorEvent"]] = relationship(  # noqa: F821
        "BehaviorEvent", back_populates="identity", cascade="all, delete-orphan"
    )
    remediations: Mapped[list["RemediationLog"]] = relationship(  # noqa: F821
        "RemediationLog", back_populates="identity", cascade="all, delete-orphan"
    )

    @property
    def is_critical(self) -> bool:
        return "prod-critical" in self.tags or "manual-only" in self.tags

    @property
    def risk_level(self) -> str:
        if self.risk_score >= 80:
            return "critical"
        elif self.risk_score >= 60:
            return "high"
        elif self.risk_score >= 40:
            return "medium"
        return "low"
