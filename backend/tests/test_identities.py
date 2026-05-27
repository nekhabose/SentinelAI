"""
Integration tests for the identities API endpoints.
Tests filtering, pagination, detail view, and score refresh.
"""
import pytest
from app.models.identity import IdentityType, IdentitySource, IdentityStatus
from tests.conftest import make_identity, make_permission, make_event


class TestListIdentities:
    def test_returns_paginated_list(self, client, db):
        for i in range(5):
            make_identity(db, name=f"svc-{i}")
        db.commit()
        resp = client.get("/api/v1/identities?page=1&page_size=3")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert data["page"] == 1
        assert data["page_size"] == 3

    def test_filter_by_type(self, client, db):
        make_identity(db, name="human1", identity_type=IdentityType.human)
        make_identity(db, name="svc1", identity_type=IdentityType.service_account)
        db.commit()
        resp = client.get("/api/v1/identities?type=human")
        assert resp.status_code == 200
        data = resp.json()
        assert all(item["type"] == "human" for item in data["items"])

    def test_filter_by_risk_level(self, client, db):
        make_identity(db, name="critical", risk_score=85.0)
        make_identity(db, name="low", risk_score=20.0)
        db.commit()
        resp = client.get("/api/v1/identities?risk_level=critical")
        assert resp.status_code == 200
        for item in resp.json()["items"]:
            assert item["risk_score"] >= 80

    def test_search_by_name(self, client, db):
        make_identity(db, name="unique-service-xyz")
        make_identity(db, name="another-service")
        db.commit()
        resp = client.get("/api/v1/identities?search=unique-service-xyz")
        assert resp.status_code == 200
        assert any("unique" in item["name"] for item in resp.json()["items"])

    def test_sort_by_risk_score_desc(self, client, db):
        make_identity(db, name="low-risk", risk_score=20.0)
        make_identity(db, name="high-risk", risk_score=90.0)
        make_identity(db, name="mid-risk", risk_score=55.0)
        db.commit()
        resp = client.get("/api/v1/identities?sort_by=risk_score&sort_dir=desc")
        assert resp.status_code == 200
        scores = [item["risk_score"] for item in resp.json()["items"]]
        assert scores == sorted(scores, reverse=True)

    def test_min_max_risk_filter(self, client, db):
        make_identity(db, name="a", risk_score=30.0)
        make_identity(db, name="b", risk_score=60.0)
        make_identity(db, name="c", risk_score=85.0)
        db.commit()
        resp = client.get("/api/v1/identities?min_risk_score=50&max_risk_score=70")
        assert resp.status_code == 200
        for item in resp.json()["items"]:
            assert 50 <= item["risk_score"] <= 70

    def test_returns_risk_level_field(self, client, db):
        make_identity(db, name="test", risk_score=85.0)
        db.commit()
        resp = client.get("/api/v1/identities?search=test")
        assert resp.status_code == 200
        items = resp.json()["items"]
        if items:
            item = next((i for i in items if i["name"] == "test"), None)
            if item:
                assert item["risk_level"] == "critical"

    def test_empty_results_returns_valid_structure(self, client, db):
        resp = client.get("/api/v1/identities?search=nonexistent_xyz_abc_123")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0


class TestGetIdentityDetail:
    def test_returns_404_for_missing_identity(self, client, db):
        resp = client.get("/api/v1/identities/nonexistent-id-123")
        assert resp.status_code == 404

    def test_returns_detail_with_permissions(self, client, db):
        identity = make_identity(db)
        make_permission(db, identity)
        db.commit()
        resp = client.get(f"/api/v1/identities/{identity.id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == identity.id
        assert "permissions" in data
        assert data["permission_count"] >= 1

    def test_detail_includes_blast_radius(self, client, db):
        identity = make_identity(db)
        db.commit()
        resp = client.get(f"/api/v1/identities/{identity.id}")
        assert resp.status_code == 200
        assert "blast_radius_score" in resp.json()

    def test_stale_permission_count_correct(self, client, db):
        identity = make_identity(db)
        make_permission(db, identity, is_stale=True)
        make_permission(db, identity, is_stale=False)
        db.commit()
        resp = client.get(f"/api/v1/identities/{identity.id}")
        assert resp.status_code == 200
        assert resp.json()["stale_permission_count"] == 1


class TestRefreshScore:
    def test_refresh_score_returns_updated_identity(self, client, db):
        identity = make_identity(db, risk_score=0.0)
        make_permission(db, identity, action="s3:*", is_wildcard=True, sensitivity="critical")
        db.commit()
        resp = client.post(f"/api/v1/identities/{identity.id}/refresh-score")
        assert resp.status_code == 200
        assert resp.json()["score_updated_at"] is not None

    def test_refresh_score_404_for_missing(self, client):
        resp = client.post("/api/v1/identities/missing-id/refresh-score")
        assert resp.status_code == 404
