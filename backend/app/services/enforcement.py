"""
Policy enforcement engine with circuit breaker.
Determines the correct remediation action for a given identity risk state.
Never auto-acts on identities tagged 'prod-critical' or 'manual-only'.
"""
from dataclasses import dataclass
from datetime import datetime
from app.config import get_settings
from app.models.remediation import ActionType

settings = get_settings()

PROTECTED_TAGS = {"prod-critical", "manual-only"}


@dataclass
class EnforcementDecision:
    action: ActionType
    requires_human_approval: bool
    reason: str
    auto_executable: bool
    priority: str  # "critical" | "high" | "medium" | "low"


class EnforcementEngine:
    """
    Circuit-breaker enforcement engine.

    Decision tree (evaluated in order):
    1. Tagged protected → alert only, page human
    2. blast_radius > 80 → quarantine + human approval required
    3. risk > 85 AND blast_radius ≤ 50 → auto-suspend
    4. risk > 70 AND blast_radius ≤ 30 → auto-reduce stale permissions
    5. risk > 50 → alert only
    6. Low risk → no action
    """

    def decide(
        self,
        risk_score: float,
        blast_radius_score: float,
        identity_tags: list[str],
    ) -> EnforcementDecision:
        tag_set = set(identity_tags or [])

        # Gate 1: Protected identity — never auto-act
        if tag_set & PROTECTED_TAGS:
            return EnforcementDecision(
                action=ActionType.alert,
                requires_human_approval=True,
                reason=f"Identity tagged as protected ({tag_set & PROTECTED_TAGS}). Alert only, human required.",
                auto_executable=False,
                priority="critical",
            )

        # Gate 2: High blast radius — quarantine and wait for human
        if blast_radius_score > settings.human_approval_blast_radius:
            return EnforcementDecision(
                action=ActionType.quarantine,
                requires_human_approval=True,
                reason=f"Blast radius {blast_radius_score:.0f} > {settings.human_approval_blast_radius:.0f}. "
                       "Quarantining pending human approval.",
                auto_executable=True,
                priority="critical",
            )

        # Gate 3: High risk, manageable blast radius → auto-suspend
        if risk_score > settings.auto_suspend_threshold and blast_radius_score <= 50:
            return EnforcementDecision(
                action=ActionType.suspend,
                requires_human_approval=False,
                reason=f"Risk score {risk_score:.0f} exceeds auto-suspend threshold "
                       f"({settings.auto_suspend_threshold:.0f}) with acceptable blast radius.",
                auto_executable=True,
                priority="critical",
            )

        # Gate 4: Elevated risk → reduce stale permissions only
        if risk_score > settings.auto_reduce_permissions_threshold and blast_radius_score <= 30:
            return EnforcementDecision(
                action=ActionType.reduce_permissions,
                requires_human_approval=False,
                reason=f"Risk score {risk_score:.0f} elevated; removing stale unused permissions.",
                auto_executable=True,
                priority="high",
            )

        # Gate 5: Medium risk → alert only
        if risk_score > settings.alert_only_threshold:
            return EnforcementDecision(
                action=ActionType.alert,
                requires_human_approval=False,
                reason=f"Risk score {risk_score:.0f} above alert threshold. Monitoring.",
                auto_executable=True,
                priority="medium",
            )

        return EnforcementDecision(
            action=ActionType.alert,
            requires_human_approval=False,
            reason="Risk within acceptable range. No action required.",
            auto_executable=False,
            priority="low",
        )

    def validate_manual_action(
        self,
        action: ActionType,
        risk_score: float,
        blast_radius_score: float,
        identity_tags: list[str],
    ) -> tuple[bool, str]:
        """Validate a human-initiated action. Returns (allowed, reason)."""
        # Revoke always requires high risk or explicit override
        if action == ActionType.revoke:
            if risk_score < 60:
                return False, "Revoke requires risk score >= 60. Use suspend for lower-risk identities."

        # Suspend of a critical resource still gets a warning
        tag_set = set(identity_tags or [])
        if action in (ActionType.suspend, ActionType.revoke) and "prod-critical" in tag_set:
            return (
                False,
                "Cannot suspend/revoke an identity tagged 'prod-critical'. Remove tag first.",
            )

        return True, "Action permitted."
