from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import RemediationLog, Identity
from app.models.remediation import TriggerSource
from app.schemas.remediation import RemediationOut, RemediationCreate, RollbackRequest
from app.services.identity_service import IdentityService
from app.services.enforcement import EnforcementEngine

router = APIRouter()
_enforcer = EnforcementEngine()


def _get_service(db: Session = Depends(get_db)) -> IdentityService:
    return IdentityService(db)


@router.get("/{identity_id}", response_model=list[RemediationOut])
def get_remediation_history(identity_id: str, db: Session = Depends(get_db)):
    logs = (
        db.query(RemediationLog)
        .filter(RemediationLog.identity_id == identity_id)
        .order_by(RemediationLog.triggered_at.desc())
        .all()
    )

    def _enrich(log: RemediationLog) -> RemediationOut:
        identity = db.get(Identity, log.identity_id)
        out = RemediationOut.model_validate(log)
        out.identity_name = identity.display_name if identity else None
        return out

    return [_enrich(log) for log in logs]


@router.post("/{identity_id}/action", response_model=RemediationOut)
def apply_action(
    identity_id: str,
    payload: RemediationCreate,
    svc: IdentityService = Depends(_get_service),
):
    identity = svc.get_by_id(identity_id)
    if not identity:
        raise HTTPException(status_code=404, detail="Identity not found")

    # Validate the action through the circuit breaker
    allowed, reason = _enforcer.validate_manual_action(
        action=payload.action_type,
        risk_score=identity.risk_score,
        blast_radius_score=0.0,
        identity_tags=identity.tags or [],
    )
    if not allowed:
        raise HTTPException(status_code=422, detail=reason)

    log = svc.apply_action(
        identity=identity,
        action=payload.action_type,
        triggered_by=TriggerSource.human,
        notes=payload.notes,
        triggered_by_user=payload.triggered_by_user,
    )
    out = RemediationOut.model_validate(log)
    out.identity_name = identity.display_name
    return out


@router.post("/rollback/{log_id}", response_model=dict)
def rollback_action(
    log_id: str,
    payload: RollbackRequest,
    svc: IdentityService = Depends(_get_service),
    db: Session = Depends(get_db),
):
    log = db.get(RemediationLog, log_id)
    if not log:
        raise HTTPException(status_code=404, detail="Remediation log entry not found")
    if log.rolled_back:
        raise HTTPException(status_code=409, detail="Action already rolled back")
    if not log.is_reversible:
        raise HTTPException(status_code=422, detail="Action is not reversible")

    success = svc.rollback_action(log, payload.rolled_back_by)
    if not success:
        raise HTTPException(status_code=500, detail="Rollback failed")
    return {"message": "Action rolled back successfully", "log_id": log_id}
