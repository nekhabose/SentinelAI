"""
Tests for the EnforcementEngine circuit breaker.
Validates all decision tree branches, protected tag handling, and manual action validation.
"""
import pytest
from app.services.enforcement import EnforcementEngine
from app.models.remediation import ActionType

engine = EnforcementEngine()


class TestDecisionTree:
    def test_protected_tag_always_alerts_only(self):
        for tag in ["prod-critical", "manual-only"]:
            decision = engine.decide(risk_score=95, blast_radius_score=90, identity_tags=[tag])
            assert decision.action == ActionType.alert
            assert decision.requires_human_approval is True
            assert decision.auto_executable is False

    def test_high_blast_radius_triggers_quarantine_with_approval(self):
        decision = engine.decide(risk_score=75, blast_radius_score=85, identity_tags=[])
        assert decision.action == ActionType.quarantine
        assert decision.requires_human_approval is True
        assert decision.auto_executable is True

    def test_auto_suspend_on_high_risk_low_blast_radius(self):
        decision = engine.decide(risk_score=88, blast_radius_score=40, identity_tags=[])
        assert decision.action == ActionType.suspend
        assert decision.requires_human_approval is False
        assert decision.auto_executable is True

    def test_reduce_permissions_on_elevated_risk(self):
        decision = engine.decide(risk_score=73, blast_radius_score=25, identity_tags=[])
        assert decision.action == ActionType.reduce_permissions
        assert decision.requires_human_approval is False

    def test_alert_only_on_medium_risk(self):
        decision = engine.decide(risk_score=55, blast_radius_score=20, identity_tags=[])
        assert decision.action == ActionType.alert
        assert decision.requires_human_approval is False
        assert decision.auto_executable is True

    def test_no_action_on_low_risk(self):
        decision = engine.decide(risk_score=30, blast_radius_score=10, identity_tags=[])
        assert decision.action == ActionType.alert
        assert decision.auto_executable is False

    def test_blast_radius_gate_overrides_high_risk(self):
        # Even with risk 95, high blast radius → quarantine not suspend
        decision = engine.decide(risk_score=95, blast_radius_score=85, identity_tags=[])
        assert decision.action == ActionType.quarantine

    def test_priority_labels_correct(self):
        critical = engine.decide(risk_score=90, blast_radius_score=40, identity_tags=[])
        medium = engine.decide(risk_score=55, blast_radius_score=20, identity_tags=[])
        low = engine.decide(risk_score=20, blast_radius_score=5, identity_tags=[])
        assert critical.priority == "critical"
        assert medium.priority == "medium"
        assert low.priority == "low"

    def test_empty_tags_not_protected(self):
        decision = engine.decide(risk_score=90, blast_radius_score=40, identity_tags=[])
        assert decision.action != ActionType.alert or decision.action == ActionType.suspend


class TestManualActionValidation:
    def test_revoke_below_threshold_rejected(self):
        allowed, reason = engine.validate_manual_action(
            action=ActionType.revoke,
            risk_score=40,
            blast_radius_score=20,
            identity_tags=[],
        )
        assert allowed is False
        assert "60" in reason

    def test_revoke_above_threshold_allowed(self):
        allowed, reason = engine.validate_manual_action(
            action=ActionType.revoke,
            risk_score=75,
            blast_radius_score=20,
            identity_tags=[],
        )
        assert allowed is True

    def test_suspend_on_prod_critical_rejected(self):
        allowed, reason = engine.validate_manual_action(
            action=ActionType.suspend,
            risk_score=90,
            blast_radius_score=30,
            identity_tags=["prod-critical"],
        )
        assert allowed is False
        assert "prod-critical" in reason

    def test_alert_always_allowed(self):
        for tags in [[], ["prod-critical"], ["manual-only"]]:
            allowed, _ = engine.validate_manual_action(
                action=ActionType.alert,
                risk_score=10,
                blast_radius_score=5,
                identity_tags=tags,
            )
            assert allowed is True

    def test_reduce_permissions_always_allowed(self):
        allowed, _ = engine.validate_manual_action(
            action=ActionType.reduce_permissions,
            risk_score=20,
            blast_radius_score=5,
            identity_tags=[],
        )
        assert allowed is True

    def test_decision_reason_is_descriptive(self):
        decision = engine.decide(risk_score=88, blast_radius_score=40, identity_tags=[])
        assert len(decision.reason) > 20
        assert isinstance(decision.reason, str)
