"""
Tests for remediation API: apply action, rollback, history, and validation.
"""
import pytest
from app.models.identity import IdentityStatus
from app.models.remediation import ActionType
from tests.conftest import make_identity, make_permission


class TestApplyAction:
    def test_suspend_identity(self, client, db):
        identity = make_identity(db, risk_score=88.0)
        db.commit()
        resp = client.post(
            f"/api/v1/remediation/{identity.id}/action",
            json={"action_type": "suspend", "triggered_by_user": "admin"},
        )
        assert resp.status_code == 200
        assert resp.json()["action_type"] == "suspend"
        db.refresh(identity)
        assert identity.status == IdentityStatus.suspended

    def test_alert_action_doesnt_change_status(self, client, db):
        identity = make_identity(db, risk_score=55.0)
        original_status = identity.status
        db.commit()
        resp = client.post(
            f"/api/v1/remediation/{identity.id}/action",
            json={"action_type": "alert", "triggered_by_user": "admin"},
        )
        assert resp.status_code == 200
        db.refresh(identity)
        assert identity.status == original_status

    def test_revoke_below_threshold_rejected(self, client, db):
        identity = make_identity(db, risk_score=30.0)
        db.commit()
        resp = client.post(
            f"/api/v1/remediation/{identity.id}/action",
            json={"action_type": "revoke", "triggered_by_user": "admin"},
        )
        assert resp.status_code == 422

    def test_suspend_prod_critical_rejected(self, client, db):
        identity = make_identity(db, risk_score=90.0, tags=["prod-critical"])
        db.commit()
        resp = client.post(
            f"/api/v1/remediation/{identity.id}/action",
            json={"action_type": "suspend", "triggered_by_user": "admin"},
        )
        assert resp.status_code == 422

    def test_reduce_permissions_removes_stale(self, client, db):
        identity = make_identity(db, risk_score=72.0)
        make_permission(db, identity, is_stale=True)
        make_permission(db, identity, is_stale=False)
        db.commit()
        original_perm_count = len(identity.permissions)
        resp = client.post(
            f"/api/v1/remediation/{identity.id}/action",
            json={"action_type": "reduce_permissions"},
        )
        assert resp.status_code == 200
        db.refresh(identity)
        assert len(identity.permissions) < original_perm_count

    def test_action_logged_in_remediation_history(self, client, db):
        identity = make_identity(db, risk_score=75.0)
        db.commit()
        client.post(
            f"/api/v1/remediation/{identity.id}/action",
            json={"action_type": "suspend"},
        )
        resp = client.get(f"/api/v1/remediation/{identity.id}")
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    def test_404_for_missing_identity(self, client, db):
        resp = client.post(
            "/api/v1/remediation/nonexistent-id/action",
            json={"action_type": "alert"},
        )
        assert resp.status_code == 404


class TestRollback:
    def test_rollback_suspend_restores_active_status(self, client, db):
        identity = make_identity(db, risk_score=88.0)
        db.commit()
        # Suspend first
        action_resp = client.post(
            f"/api/v1/remediation/{identity.id}/action",
            json={"action_type": "suspend", "triggered_by_user": "admin"},
        )
        assert action_resp.status_code == 200
        log_id = action_resp.json()["id"]

        # Rollback
        rollback_resp = client.post(
            f"/api/v1/remediation/rollback/{log_id}",
            json={"rolled_back_by": "admin"},
        )
        assert rollback_resp.status_code == 200
        db.refresh(identity)
        assert identity.status == IdentityStatus.active

    def test_double_rollback_rejected(self, client, db):
        identity = make_identity(db, risk_score=88.0)
        db.commit()
        action_resp = client.post(
            f"/api/v1/remediation/{identity.id}/action",
            json={"action_type": "suspend"},
        )
        log_id = action_resp.json()["id"]
        client.post(f"/api/v1/remediation/rollback/{log_id}", json={"rolled_back_by": "admin"})
        resp2 = client.post(f"/api/v1/remediation/rollback/{log_id}", json={"rolled_back_by": "admin"})
        assert resp2.status_code == 409

    def test_rollback_404_for_missing_log(self, client, db):
        resp = client.post("/api/v1/remediation/rollback/nonexistent-log-id", json={"rolled_back_by": "admin"})
        assert resp.status_code == 404


class TestRemediationHistory:
    def test_history_returns_empty_list_for_clean_identity(self, client, db):
        identity = make_identity(db)
        db.commit()
        resp = client.get(f"/api/v1/remediation/{identity.id}")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_history_ordered_by_triggered_at_desc(self, client, db):
        identity = make_identity(db, risk_score=75.0)
        db.commit()
        # Create two actions
        for _ in range(2):
            client.post(
                f"/api/v1/remediation/{identity.id}/action",
                json={"action_type": "alert"},
            )
        resp = client.get(f"/api/v1/remediation/{identity.id}")
        assert resp.status_code == 200
        logs = resp.json()
        assert len(logs) == 2
        # Most recent first
        assert logs[0]["triggered_at"] >= logs[1]["triggered_at"]
