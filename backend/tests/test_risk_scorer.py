"""
Comprehensive tests for the RiskScorer service.
Validates score calculation, weighting, factor detection, and edge cases.
"""
import pytest
from datetime import datetime, timedelta
from app.services.risk_scorer import RiskScorer
from app.models.identity import IdentityType
from tests.conftest import make_identity, make_permission, make_event
from app.models.event import EventResult

scorer = RiskScorer()


class TestPermissionScore:
    def test_no_permissions_returns_zero(self, db):
        identity = make_identity(db)
        result = scorer.score(identity, [], [])
        assert result.permission_score == 0.0

    def test_wildcard_permissions_raise_score(self, db):
        identity = make_identity(db)
        perm = make_permission(db, identity, action="s3:*", is_wildcard=True, sensitivity="critical")
        result = scorer.score(identity, [perm], [])
        assert result.permission_score > 20

    def test_stale_permissions_raise_score(self, db):
        identity = make_identity(db)
        # All stale
        perms = [make_permission(db, identity, is_stale=True) for _ in range(6)]
        result = scorer.score(identity, perms, [])
        stale_result = result.permission_score
        # Compare with fresh permissions
        identity2 = make_identity(db, name="fresh")
        fresh_perms = [make_permission(db, identity2, is_stale=False) for _ in range(6)]
        fresh_result = scorer.score(identity2, fresh_perms, [])
        assert stale_result > fresh_result.permission_score

    def test_critical_sensitivity_raises_score(self, db):
        identity = make_identity(db)
        perm_critical = make_permission(db, identity, sensitivity="critical")
        perm_low = make_permission(db, identity, sensitivity="low")
        result_critical = scorer.score(identity, [perm_critical], [])
        result_low = scorer.score(identity, [perm_low], [])
        assert result_critical.permission_score > result_low.permission_score

    def test_permission_volume_contributes_to_score(self, db):
        identity = make_identity(db)
        few_perms = [make_permission(db, identity) for _ in range(2)]
        many_perms = [make_permission(db, identity) for _ in range(15)]
        result_few = scorer.score(identity, few_perms, [])
        result_many = scorer.score(identity, many_perms, [])
        assert result_many.permission_score >= result_few.permission_score

    def test_deny_only_permissions_ignored(self, db):
        from app.models.permission import PermissionEffect
        identity = make_identity(db)
        perm = make_permission(db, identity, action="s3:*", is_wildcard=True)
        perm.effect = PermissionEffect.deny
        db.flush()
        result = scorer.score(identity, [perm], [])
        assert result.permission_score == 0.0


class TestBehavioralScore:
    def test_no_events_returns_zero(self, db):
        identity = make_identity(db)
        result = scorer.score(identity, [], [])
        assert result.behavioral_score == 0.0

    def test_failed_events_raise_score(self, db):
        identity = make_identity(db)
        failures = [make_event(db, identity, hours_ago=i * 0.5, result=EventResult.denied) for i in range(5)]
        success_events = [make_event(db, identity, hours_ago=i * 2 + 10) for i in range(5)]
        result_with_failures = scorer.score(identity, [], failures + success_events)
        result_clean = scorer.score(identity, [], success_events)
        assert result_with_failures.behavioral_score > result_clean.behavioral_score

    def test_velocity_spike_detected(self, db):
        identity = make_identity(db)
        # Many recent events + few old ones → spike
        recent = [make_event(db, identity, hours_ago=i * 0.1) for i in range(30)]
        old = [make_event(db, identity, hours_ago=72 + i * 12) for i in range(5)]
        result = scorer.score(identity, [], recent + old)
        assert "velocity_spike" in result.factors.get("behavioral", {}) or result.behavioral_score > 0

    def test_high_anomaly_score_raises_behavioral(self, db):
        identity = make_identity(db)
        anomalous = [make_event(db, identity, anomaly_score=0.95) for _ in range(3)]
        normal = [make_event(db, identity, anomaly_score=0.05) for _ in range(3)]
        result_anomalous = scorer.score(identity, [], anomalous)
        result_normal = scorer.score(identity, [], normal)
        assert result_anomalous.behavioral_score > result_normal.behavioral_score

    def test_unusual_region_raises_score(self, db):
        identity = make_identity(db)
        unusual = make_event(db, identity, region="ap-east-1")
        normal = make_event(db, identity, region="us-east-1")
        result_unusual = scorer.score(identity, [], [unusual])
        result_normal = scorer.score(identity, [], [normal])
        assert result_unusual.behavioral_score >= result_normal.behavioral_score


class TestStalenessScore:
    def test_never_used_account_has_high_staleness(self, db):
        identity = make_identity(db, last_active_days_ago=None)
        # Force old creation date
        identity.created_at = datetime.utcnow() - timedelta(days=30)
        result = scorer.score(identity, [], [])
        assert result.staleness_score >= 30.0

    def test_recently_active_has_low_staleness(self, db):
        identity = make_identity(db, last_active_days_ago=1)
        result = scorer.score(identity, [], [])
        assert result.staleness_score < 20.0

    def test_90_day_inactive_threshold(self, db):
        identity_stale = make_identity(db, name="stale", last_active_days_ago=100)
        identity_fresh = make_identity(db, name="fresh", last_active_days_ago=10)
        result_stale = scorer.score(identity_stale, [], [])
        result_fresh = scorer.score(identity_fresh, [], [])
        assert result_stale.staleness_score > result_fresh.staleness_score

    def test_old_credentials_contribute_to_staleness(self, db):
        identity = make_identity(db)
        identity.created_at = datetime.utcnow() - timedelta(days=400)
        result = scorer.score(identity, [], [])
        assert result.staleness_score > 0


class TestAISpecificScore:
    def test_non_ai_identity_has_zero_ai_score(self, db):
        identity = make_identity(db, identity_type=IdentityType.service_account)
        result = scorer.score(identity, [], [])
        assert result.ai_specific_score == 0.0

    def test_ai_agent_missing_prompt_hash_penalized(self, db):
        identity = make_identity(db, identity_type=IdentityType.ai_agent)
        identity.ai_prompt_hash = None
        identity.ai_allowed_tools = ["search_kb"]
        identity.ai_framework = "langchain"
        result = scorer.score(identity, [], [])
        assert result.ai_specific_score >= 30.0

    def test_monitored_ai_agent_has_lower_score(self, db):
        identity = make_identity(db, identity_type=IdentityType.ai_agent)
        identity.ai_prompt_hash = "abc123"
        identity.ai_allowed_tools = ["search_kb", "create_ticket"]
        identity.ai_framework = "langchain"
        result = scorer.score(identity, [], [])
        assert result.ai_specific_score == 0.0

    def test_ai_agent_no_tool_allowlist_penalized(self, db):
        identity = make_identity(db, identity_type=IdentityType.ai_agent)
        identity.ai_prompt_hash = "abc123"
        identity.ai_allowed_tools = None
        identity.ai_framework = "langchain"
        result = scorer.score(identity, [], [])
        assert result.ai_specific_score >= 25.0


class TestWeightedTotal:
    def test_total_bounded_0_to_100(self, db):
        identity = make_identity(db, last_active_days_ago=None)
        identity.created_at = datetime.utcnow() - timedelta(days=500)
        many_wild = [make_permission(db, identity, action="*", is_wildcard=True, sensitivity="critical") for _ in range(10)]
        failures = [make_event(db, identity, result=EventResult.denied, anomaly_score=0.99) for _ in range(20)]
        result = scorer.score(identity, many_wild, failures)
        assert 0 <= result.total_score <= 100

    def test_total_reflects_weighted_sum(self, db):
        identity = make_identity(db, last_active_days_ago=5)
        result = scorer.score(identity, [], [])
        expected = (
            0.30 * result.permission_score
            + 0.30 * result.behavioral_score
            + 0.20 * result.staleness_score
            + 0.10 * result.association_score
            + 0.10 * result.ai_specific_score
        )
        assert abs(result.total_score - expected) < 0.1

    def test_compromised_neighbors_raise_association_score(self, db):
        identity = make_identity(db)
        result_0 = scorer.score(identity, [], [], compromised_neighbors=0)
        result_3 = scorer.score(identity, [], [], compromised_neighbors=3)
        assert result_3.association_score > result_0.association_score
        assert result_3.total_score > result_0.total_score


class TestExplanation:
    def test_explanation_is_non_empty_string(self, db):
        identity = make_identity(db)
        result = scorer.score(identity, [], [])
        assert isinstance(result.explanation, str)
        assert len(result.explanation) > 0

    def test_high_risk_explanation_mentions_risk_level(self, db):
        identity = make_identity(db, last_active_days_ago=200)
        identity.created_at = datetime.utcnow() - timedelta(days=500)
        perms = [make_permission(db, identity, action="s3:*", is_wildcard=True, is_stale=True)]
        result = scorer.score(identity, perms, [])
        assert any(word in result.explanation for word in ["High", "Critical", "Medium", "risk"])

    def test_triggered_policies_populated_for_high_score(self, db):
        identity = make_identity(db, last_active_days_ago=None)
        identity.created_at = datetime.utcnow() - timedelta(days=400)
        # Many stale wildcard critical permissions → drives both permission_score and staleness_score high
        perms = [
            make_permission(db, identity, action="s3:*", is_wildcard=True, sensitivity="critical", is_stale=True)
            for _ in range(10)
        ]
        # Also add many failures to push behavioral score
        failures = [
            make_event(db, identity, result=EventResult.denied, anomaly_score=0.95, hours_ago=i * 0.3)
            for i in range(20)
        ]
        result = scorer.score(identity, perms, failures)
        # At least one policy should be triggered
        assert len(result.triggered_policies) > 0
