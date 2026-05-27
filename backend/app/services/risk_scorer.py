from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from app.config import get_settings

if TYPE_CHECKING:
    from app.models import Identity, Permission, BehaviorEvent

settings = get_settings()

# Sensitivity multipliers for permission risk
SENSITIVITY_MULTIPLIERS = {"critical": 3.0, "high": 2.0, "medium": 1.5, "low": 1.0}

# AWS regions that are unusual for most orgs
UNUSUAL_REGIONS = {"ap-east-1", "me-south-1", "af-south-1", "eu-south-1"}


@dataclass
class RiskResult:
    total_score: float
    permission_score: float
    behavioral_score: float
    staleness_score: float
    association_score: float
    ai_specific_score: float
    explanation: str
    factors: dict = field(default_factory=dict)
    triggered_policies: list[str] = field(default_factory=list)


class RiskScorer:
    """
    Calculates multi-factor risk scores for identities.

    Score formula:
      total = 0.30 * permission + 0.30 * behavioral +
              0.20 * staleness + 0.10 * association + 0.10 * ai_specific
    All sub-scores are normalized to [0, 100].
    """

    def __init__(self):
        self.w = {
            "permission": settings.weight_permission,
            "behavioral": settings.weight_behavioral,
            "staleness": settings.weight_staleness,
            "association": settings.weight_association,
            "ai_specific": settings.weight_ai_specific,
        }

    def score(
        self,
        identity: "Identity",
        permissions: list["Permission"],
        recent_events: list["BehaviorEvent"],
        compromised_neighbors: int = 0,
    ) -> RiskResult:
        p_score, p_factors = self._permission_score(permissions)
        b_score, b_factors = self._behavioral_score(identity, recent_events)
        s_score, s_factors = self._staleness_score(identity, permissions)
        a_score, a_factors = self._association_score(compromised_neighbors)
        ai_score, ai_factors = self._ai_specific_score(identity)

        # Weighted total, clamped to [0, 100]
        total = min(100.0, max(0.0, (
            self.w["permission"] * p_score
            + self.w["behavioral"] * b_score
            + self.w["staleness"] * s_score
            + self.w["association"] * a_score
            + self.w["ai_specific"] * ai_score
        )))

        explanation = self._build_explanation(total, p_score, b_score, s_score, p_factors, b_factors, s_factors)
        triggered = self._triggered_policies(total, p_score, b_score, s_score, identity)

        return RiskResult(
            total_score=round(total, 2),
            permission_score=round(p_score, 2),
            behavioral_score=round(b_score, 2),
            staleness_score=round(s_score, 2),
            association_score=round(a_score, 2),
            ai_specific_score=round(ai_score, 2),
            explanation=explanation,
            factors={
                "permission": p_factors,
                "behavioral": b_factors,
                "staleness": s_factors,
                "association": a_factors,
                "ai_specific": ai_factors,
            },
            triggered_policies=triggered,
        )

    # ── Permission Score ───────────────────────────────────────────────────────

    def _permission_score(self, permissions: list["Permission"]) -> tuple[float, dict]:
        if not permissions:
            return 0.0, {"reason": "no permissions found"}

        allow_perms = [p for p in permissions if p.effect.value == "allow"]
        if not allow_perms:
            return 0.0, {"reason": "only deny permissions"}

        factors = {}
        score = 0.0

        # Wildcard/admin permissions — very high risk
        wildcards = [p for p in allow_perms if p.is_wildcard or p.is_admin]
        wildcard_pct = len(wildcards) / len(allow_perms)
        if wildcards:
            score += min(35.0, wildcard_pct * 60 + 15)
            factors["wildcard_permissions"] = {
                "count": len(wildcards),
                "pct": round(wildcard_pct * 100, 1),
                "contribution": round(min(35.0, wildcard_pct * 60 + 15), 2),
            }

        # Unused/stale permissions — privilege creep
        stale = [p for p in allow_perms if p.is_stale]
        stale_pct = len(stale) / len(allow_perms)
        if stale_pct > 0.3:
            contribution = min(25.0, stale_pct * 35)
            score += contribution
            factors["stale_permissions"] = {
                "count": len(stale),
                "pct": round(stale_pct * 100, 1),
                "contribution": round(contribution, 2),
            }

        # Sensitive resource access
        critical_perms = [p for p in allow_perms if p.sensitivity in ("critical", "high")]
        if critical_perms:
            contribution = min(25.0, len(critical_perms) * 3)
            score += contribution
            factors["sensitive_resource_access"] = {
                "count": len(critical_perms),
                "contribution": round(contribution, 2),
            }

        # Raw volume of permissions (blast radius proxy)
        volume_score = min(15.0, len(allow_perms) * 0.3)
        score += volume_score
        factors["permission_volume"] = {
            "count": len(allow_perms),
            "contribution": round(volume_score, 2),
        }

        return min(100.0, score), factors

    # ── Behavioral Score ───────────────────────────────────────────────────────

    def _behavioral_score(
        self, identity: "Identity", events: list["BehaviorEvent"]
    ) -> tuple[float, dict]:
        if not events:
            return 0.0, {"reason": "no recent events"}

        now = datetime.utcnow()
        last_24h = [e for e in events if (now - e.timestamp).total_seconds() < 86400]
        last_7d = [e for e in events if (now - e.timestamp).days < 7]

        factors = {}
        score = 0.0

        # Failed auth / denied events
        failures_24h = [e for e in last_24h if e.is_failed]
        if failures_24h:
            fail_rate = len(failures_24h) / max(len(last_24h), 1)
            contribution = min(30.0, fail_rate * 50 + len(failures_24h) * 2)
            score += contribution
            factors["failed_events_24h"] = {
                "count": len(failures_24h),
                "fail_rate": round(fail_rate, 3),
                "contribution": round(contribution, 2),
            }

        # Velocity spike: compare last 24h to 7-day avg
        daily_avg = len(last_7d) / 7
        if daily_avg > 0 and len(last_24h) > daily_avg * 3:
            spike_ratio = len(last_24h) / daily_avg
            contribution = min(25.0, (spike_ratio - 3) * 5)
            score += contribution
            factors["velocity_spike"] = {
                "last_24h": len(last_24h),
                "daily_avg": round(daily_avg, 1),
                "spike_ratio": round(spike_ratio, 2),
                "contribution": round(contribution, 2),
            }

        # Unusual region access
        unusual = [e for e in last_7d if e.region and e.region in UNUSUAL_REGIONS]
        if unusual:
            contribution = min(20.0, len(unusual) * 5)
            score += contribution
            factors["unusual_region_access"] = {
                "regions": list({e.region for e in unusual}),
                "count": len(unusual),
                "contribution": round(contribution, 2),
            }

        # High existing anomaly scores
        scored_events = [e for e in events if e.anomaly_score is not None]
        if scored_events:
            avg_anomaly = sum(e.anomaly_score for e in scored_events) / len(scored_events)
            contribution = min(25.0, avg_anomaly * 30)
            score += contribution
            factors["avg_anomaly_score"] = {
                "value": round(avg_anomaly, 3),
                "contribution": round(contribution, 2),
            }

        return min(100.0, score), factors

    # ── Staleness Score ────────────────────────────────────────────────────────

    def _staleness_score(
        self, identity: "Identity", permissions: list["Permission"]
    ) -> tuple[float, dict]:
        now = datetime.utcnow()
        factors = {}
        score = 0.0

        # Days since last activity
        if identity.last_active_at:
            days_inactive = (now - identity.last_active_at).days
            if days_inactive > settings.staleness_critical_days:
                contribution = min(35.0, 20 + (days_inactive - settings.staleness_critical_days) * 0.3)
                score += contribution
                factors["days_inactive"] = {
                    "days": days_inactive,
                    "threshold": settings.staleness_critical_days,
                    "contribution": round(contribution, 2),
                }
            elif days_inactive > settings.staleness_warning_days:
                contribution = min(15.0, (days_inactive - settings.staleness_warning_days) * 0.5)
                score += contribution
                factors["days_inactive"] = {
                    "days": days_inactive,
                    "threshold": settings.staleness_warning_days,
                    "contribution": round(contribution, 2),
                }
        else:
            # No last active date = never used
            account_age = (now - identity.created_at).days if identity.created_at else 0
            if account_age > 7:
                score += 30.0
                factors["never_used"] = {"account_age_days": account_age, "contribution": 30.0}

        # Unused permissions
        allow_perms = [p for p in permissions if p.effect.value == "allow"]
        if allow_perms:
            stale = [p for p in allow_perms if p.is_stale]
            stale_pct = len(stale) / len(allow_perms)
            if stale_pct > 0.5:
                contribution = min(30.0, stale_pct * 35)
                score += contribution
                factors["unused_permissions"] = {
                    "pct": round(stale_pct * 100, 1),
                    "count": len(stale),
                    "contribution": round(contribution, 2),
                }

        # Old API keys / credentials
        if identity.created_at:
            credential_age_days = (now - identity.created_at).days
            if credential_age_days > settings.credential_age_warning_days:
                contribution = min(20.0, (credential_age_days - settings.credential_age_warning_days) * 0.15)
                score += contribution
                factors["old_credentials"] = {
                    "age_days": credential_age_days,
                    "contribution": round(contribution, 2),
                }

        return min(100.0, score), factors

    # ── Association Score ──────────────────────────────────────────────────────

    def _association_score(self, compromised_neighbors: int) -> tuple[float, dict]:
        if compromised_neighbors == 0:
            return 0.0, {}
        score = min(100.0, compromised_neighbors * 25)
        return score, {"compromised_neighbors": compromised_neighbors, "contribution": round(score, 2)}

    # ── AI-Specific Score ──────────────────────────────────────────────────────

    def _ai_specific_score(self, identity: "Identity") -> tuple[float, dict]:
        from app.models.identity import IdentityType
        if identity.type != IdentityType.ai_agent:
            return 0.0, {}

        factors = {}
        score = 0.0

        # Check for missing prompt hash (unregistered/unmonitored agent)
        if not identity.ai_prompt_hash:
            score += 30.0
            factors["missing_prompt_hash"] = {"contribution": 30.0}

        # Check for unconstrained tool access
        if not identity.ai_allowed_tools or len(identity.ai_allowed_tools) == 0:
            score += 25.0
            factors["no_tool_allowlist"] = {"contribution": 25.0}

        # Check for no framework metadata
        if not identity.ai_framework:
            score += 15.0
            factors["unknown_framework"] = {"contribution": 15.0}

        return min(100.0, score), factors

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _build_explanation(
        self,
        total: float,
        p_score: float,
        b_score: float,
        s_score: float,
        p_factors: dict,
        b_factors: dict,
        s_factors: dict,
    ) -> str:
        parts = []

        if "wildcard_permissions" in p_factors:
            d = p_factors["wildcard_permissions"]
            parts.append(f"{d['count']} wildcard/admin permissions (+{d['contribution']:.0f}pts)")

        if "stale_permissions" in p_factors:
            d = p_factors["stale_permissions"]
            parts.append(f"{d['pct']}% permissions unused in 90 days (+{d['contribution']:.0f}pts)")

        if "failed_events_24h" in b_factors:
            d = b_factors["failed_events_24h"]
            parts.append(f"{d['count']} auth failures in 24h (+{d['contribution']:.0f}pts)")

        if "velocity_spike" in b_factors:
            d = b_factors["velocity_spike"]
            parts.append(f"API call spike {d['spike_ratio']:.1f}x normal rate (+{d['contribution']:.0f}pts)")

        if "days_inactive" in s_factors:
            d = s_factors["days_inactive"]
            parts.append(f"Inactive for {d['days']} days (+{d['contribution']:.0f}pts)")

        if "never_used" in s_factors:
            parts.append("Account never used since creation (+30pts)")

        if not parts:
            if total < 20:
                return "Low risk: normal activity and minimal permissions."
            return "Elevated risk across multiple factors."

        risk_label = "Critical" if total >= 80 else "High" if total >= 60 else "Medium"
        return f"{risk_label} risk: {'; '.join(parts[:3])}."

    def _triggered_policies(
        self, total: float, p_score: float, b_score: float, s_score: float, identity: "Identity"
    ) -> list[str]:
        policies = []
        if total >= 80:
            policies.append("RISK_CRITICAL")
        if total >= 60:
            policies.append("RISK_HIGH")
        if p_score >= 70:
            policies.append("PERMISSION_OVERPROVISIONED")
        if b_score >= 70:
            policies.append("BEHAVIORAL_ANOMALY")
        if s_score >= 60:
            policies.append("IDENTITY_STALE")
        if identity.type.value == "ai_agent" and not getattr(identity, "ai_prompt_hash", None):
            policies.append("AI_AGENT_UNMONITORED")
        return policies
