from datetime import datetime
from pydantic import BaseModel


class RiskBreakdown(BaseModel):
    permission_score: float
    behavioral_score: float
    staleness_score: float
    association_score: float
    ai_specific_score: float
    total_score: float
    explanation: str
    factors: dict


class RiskScoreOut(BaseModel):
    identity_id: str
    timestamp: datetime
    total_score: float
    risk_level: str
    breakdown: RiskBreakdown
    triggered_policies: list[str]


class RiskTrend(BaseModel):
    timestamp: datetime
    score: float
    risk_level: str


class TypeDistribution(BaseModel):
    type: str
    count: int
    avg_risk: float


class RiskDistribution(BaseModel):
    critical: int
    high: int
    medium: int
    low: int


class DashboardStats(BaseModel):
    total_identities: int
    at_risk_count: int           # risk_score > 60
    critical_count: int          # risk_score > 80
    ai_agent_count: int
    pending_actions: int
    suspended_count: int
    stale_identities: int
    new_identities_24h: int
    risk_distribution: RiskDistribution
    type_distribution: list[TypeDistribution]
    top_critical: list[dict]
    recent_alerts: list[dict]
