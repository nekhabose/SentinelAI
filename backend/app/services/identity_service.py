from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, and_
from app.models import Identity, Permission, BehaviorEvent, RemediationLog
from app.models.identity import IdentityType, IdentityStatus
from app.models.remediation import ActionType, TriggerSource
from app.schemas.identity import IdentityFilter
from app.services.risk_scorer import RiskScorer
from app.services.graph_service import get_graph_service

_scorer = RiskScorer()


class IdentityService:
    """Handles all identity CRUD, risk scoring updates, and remediation actions."""

    def __init__(self, db: Session):
        self.db = db

    # ── Queries ────────────────────────────────────────────────────────────────

    def get_by_id(self, identity_id: str) -> Identity | None:
        return self.db.get(Identity, identity_id)

    def list_identities(
        self,
        filters: IdentityFilter,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "risk_score",
        sort_dir: str = "desc",
    ) -> tuple[list[Identity], int]:
        q = self.db.query(Identity)

        if filters.type:
            q = q.filter(Identity.type.in_(filters.type))
        if filters.source:
            q = q.filter(Identity.source.in_(filters.source))
        if filters.status:
            q = q.filter(Identity.status.in_(filters.status))
        if filters.min_risk_score is not None:
            q = q.filter(Identity.risk_score >= filters.min_risk_score)
        if filters.max_risk_score is not None:
            q = q.filter(Identity.risk_score <= filters.max_risk_score)
        if filters.risk_level:
            risk_conditions = []
            for level in filters.risk_level:
                if level == "critical":
                    risk_conditions.append(Identity.risk_score >= 80)
                elif level == "high":
                    risk_conditions.append(and_(Identity.risk_score >= 60, Identity.risk_score < 80))
                elif level == "medium":
                    risk_conditions.append(and_(Identity.risk_score >= 40, Identity.risk_score < 60))
                elif level == "low":
                    risk_conditions.append(Identity.risk_score < 40)
            if risk_conditions:
                q = q.filter(or_(*risk_conditions))
        if filters.search:
            term = f"%{filters.search}%"
            q = q.filter(
                or_(Identity.name.ilike(term), Identity.display_name.ilike(term))
            )

        total = q.count()

        sort_col = getattr(Identity, sort_by, Identity.risk_score)
        if sort_dir == "desc":
            q = q.order_by(sort_col.desc())
        else:
            q = q.order_by(sort_col.asc())

        offset = (page - 1) * page_size
        items = q.offset(offset).limit(page_size).all()
        return items, total

    def get_detail(self, identity: Identity) -> dict:
        """Enrich identity with aggregated stats for the detail view."""
        graph = get_graph_service()
        br = graph.compute_blast_radius(identity.id)

        now = datetime.utcnow()
        from datetime import timedelta
        recent_events = (
            self.db.query(BehaviorEvent)
            .filter(
                BehaviorEvent.identity_id == identity.id,
                BehaviorEvent.timestamp >= now - timedelta(days=30),
            )
            .all()
        )
        failed_24h = [
            e for e in recent_events
            if e.is_failed and (now - e.timestamp).total_seconds() < 86400
        ]

        return {
            "identity": identity,
            "blast_radius_score": br.score,
            "blast_radius_data": br.graph_data,
            "permission_count": len(identity.permissions),
            "stale_permission_count": sum(1 for p in identity.permissions if p.is_stale),
            "wildcard_permission_count": sum(1 for p in identity.permissions if p.is_wildcard),
            "recent_event_count": len(recent_events),
            "failed_event_count_24h": len(failed_24h),
            "remediation_count": len(identity.remediations),
        }

    # ── Risk Scoring ───────────────────────────────────────────────────────────

    def refresh_risk_score(self, identity: Identity) -> Identity:
        """Recompute and persist the risk score for a single identity."""
        graph = get_graph_service()
        compromised_neighbors = graph.get_compromised_neighbor_count(
            identity.id,
            compromised_ids=self._get_compromised_ids(),
        )

        from datetime import timedelta
        now = datetime.utcnow()
        recent_events = (
            self.db.query(BehaviorEvent)
            .filter(
                BehaviorEvent.identity_id == identity.id,
                BehaviorEvent.timestamp >= now - timedelta(days=30),
            )
            .all()
        )

        result = _scorer.score(
            identity=identity,
            permissions=identity.permissions,
            recent_events=recent_events,
            compromised_neighbors=compromised_neighbors,
        )

        identity.risk_score = result.total_score
        identity.permission_score = result.permission_score
        identity.behavioral_score = result.behavioral_score
        identity.staleness_score = result.staleness_score
        identity.association_score = result.association_score
        identity.ai_specific_score = result.ai_specific_score
        identity.risk_explanation = result.explanation
        identity.score_updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(identity)
        return identity

    def refresh_all_scores(self) -> int:
        """Batch-refresh all identity scores. Returns count updated."""
        identities = self.db.query(Identity).all()
        for identity in identities:
            self.refresh_risk_score(identity)
        return len(identities)

    # ── Remediation ────────────────────────────────────────────────────────────

    def apply_action(
        self,
        identity: Identity,
        action: ActionType,
        triggered_by: TriggerSource,
        notes: str | None,
        triggered_by_user: str = "system",
    ) -> RemediationLog:
        """Apply a remediation action and log it."""
        graph = get_graph_service()
        br = graph.compute_blast_radius(identity.id)

        # Snapshot permissions before change
        permissions_snapshot = [
            {"id": p.id, "resource": p.resource, "action": p.action}
            for p in identity.permissions
        ]

        log = RemediationLog(
            identity_id=identity.id,
            action_type=action,
            triggered_by=triggered_by,
            triggered_by_user=triggered_by_user,
            risk_score_at=identity.risk_score,
            blast_radius_at=br.score,
            changed_permissions={"before": permissions_snapshot, "after": []},
            notes=notes,
        )

        if action == ActionType.suspend:
            identity.status = IdentityStatus.suspended

        elif action == ActionType.revoke:
            identity.status = IdentityStatus.revoked

        elif action == ActionType.quarantine:
            identity.status = IdentityStatus.pending_review

        elif action == ActionType.reduce_permissions:
            removed = self._remove_stale_permissions(identity)
            log.changed_permissions["after"] = removed
            identity.status = IdentityStatus.active

        elif action == ActionType.alert:
            identity.status = IdentityStatus.active  # no status change for alerts

        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def rollback_action(self, log: RemediationLog, rolled_back_by: str) -> bool:
        """Reverse a remediation action. Returns True on success."""
        if not log.is_reversible or log.rolled_back:
            return False

        identity = self.db.get(Identity, log.identity_id)
        if not identity:
            return False

        if log.action_type in (ActionType.suspend, ActionType.quarantine):
            identity.status = IdentityStatus.active

        elif log.action_type == ActionType.reduce_permissions:
            # Restore removed permissions
            before = log.changed_permissions.get("before", [])
            after_ids = {p["id"] for p in log.changed_permissions.get("after", [])}
            if after_ids:
                self.db.query(Permission).filter(Permission.id.in_(after_ids)).delete()

        log.rolled_back = True
        log.rolled_back_at = datetime.utcnow()
        log.rolled_back_by = rolled_back_by
        self.db.commit()
        return True

    # ── Dashboard Stats ────────────────────────────────────────────────────────

    def get_dashboard_stats(self) -> dict:
        from datetime import timedelta
        now = datetime.utcnow()

        total = self.db.query(func.count(Identity.id)).scalar()
        at_risk = self.db.query(func.count(Identity.id)).filter(Identity.risk_score >= 60).scalar()
        critical = self.db.query(func.count(Identity.id)).filter(Identity.risk_score >= 80).scalar()
        ai_agents = self.db.query(func.count(Identity.id)).filter(
            Identity.type == IdentityType.ai_agent
        ).scalar()
        pending = self.db.query(func.count(Identity.id)).filter(
            Identity.status == IdentityStatus.pending_review
        ).scalar()
        suspended = self.db.query(func.count(Identity.id)).filter(
            Identity.status == IdentityStatus.suspended
        ).scalar()
        new_24h = self.db.query(func.count(Identity.id)).filter(
            Identity.created_at >= now - timedelta(hours=24)
        ).scalar()

        stale = self.db.query(func.count(Identity.id)).filter(
            or_(
                Identity.last_active_at <= now - timedelta(days=90),
                Identity.last_active_at.is_(None),
            )
        ).scalar()

        distribution = {
            "critical": self.db.query(func.count(Identity.id)).filter(Identity.risk_score >= 80).scalar(),
            "high": self.db.query(func.count(Identity.id)).filter(
                and_(Identity.risk_score >= 60, Identity.risk_score < 80)
            ).scalar(),
            "medium": self.db.query(func.count(Identity.id)).filter(
                and_(Identity.risk_score >= 40, Identity.risk_score < 60)
            ).scalar(),
            "low": self.db.query(func.count(Identity.id)).filter(Identity.risk_score < 40).scalar(),
        }

        type_dist = (
            self.db.query(Identity.type, func.count(Identity.id), func.avg(Identity.risk_score))
            .group_by(Identity.type)
            .all()
        )

        top_critical = (
            self.db.query(Identity)
            .filter(Identity.risk_score >= 70)
            .order_by(Identity.risk_score.desc())
            .limit(5)
            .all()
        )

        recent_remediations = (
            self.db.query(RemediationLog)
            .order_by(RemediationLog.triggered_at.desc())
            .limit(10)
            .all()
        )

        return {
            "total_identities": total,
            "at_risk_count": at_risk,
            "critical_count": critical,
            "ai_agent_count": ai_agents,
            "pending_actions": pending,
            "suspended_count": suspended,
            "stale_identities": stale,
            "new_identities_24h": new_24h,
            "risk_distribution": distribution,
            "type_distribution": [
                {"type": t.value, "count": c, "avg_risk": round(a or 0, 1)}
                for t, c, a in type_dist
            ],
            "top_critical": [
                {"id": i.id, "name": i.display_name, "type": i.type.value,
                 "risk_score": i.risk_score, "risk_level": i.risk_level,
                 "status": i.status.value}
                for i in top_critical
            ],
            "recent_alerts": [
                {"id": r.id, "identity_id": r.identity_id, "action": r.action_type.value,
                 "triggered_at": r.triggered_at.isoformat(), "risk_score_at": r.risk_score_at}
                for r in recent_remediations
            ],
        }

    # ── Private Helpers ────────────────────────────────────────────────────────

    def _get_compromised_ids(self) -> set[str]:
        rows = (
            self.db.query(Identity.id)
            .filter(Identity.status == IdentityStatus.suspended)
            .all()
        )
        return {r[0] for r in rows}

    def _remove_stale_permissions(self, identity: Identity) -> list[dict]:
        stale = [p for p in identity.permissions if p.is_stale]
        removed = [{"id": p.id, "resource": p.resource, "action": p.action} for p in stale]
        for p in stale:
            self.db.delete(p)
        return removed
