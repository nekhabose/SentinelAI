from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from math import ceil
from app.database import get_db
from app.schemas.identity import IdentityOut, IdentityDetail, IdentityListResponse, IdentityFilter, PermissionSummary
from app.services.identity_service import IdentityService
from app.services.graph_service import get_graph_service

router = APIRouter()


def _get_service(db: Session = Depends(get_db)) -> IdentityService:
    return IdentityService(db)


@router.get("", response_model=IdentityListResponse)
def list_identities(
    type: list[str] | None = Query(None),
    source: list[str] | None = Query(None),
    status: list[str] | None = Query(None),
    risk_level: list[str] | None = Query(None),
    min_risk_score: float | None = Query(None),
    max_risk_score: float | None = Query(None),
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("risk_score"),
    sort_dir: str = Query("desc"),
    svc: IdentityService = Depends(_get_service),
):
    from app.models.identity import IdentityType, IdentitySource, IdentityStatus

    def _parse_enum(values, enum_cls):
        if not values:
            return None
        return [enum_cls(v) for v in values]

    filters = IdentityFilter(
        type=_parse_enum(type, IdentityType),
        source=_parse_enum(source, IdentitySource),
        status=_parse_enum(status, IdentityStatus),
        risk_level=risk_level,
        min_risk_score=min_risk_score,
        max_risk_score=max_risk_score,
        search=search,
    )
    items, total = svc.list_identities(filters, page, page_size, sort_by, sort_dir)
    return IdentityListResponse(
        items=[IdentityOut.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 1,
    )


@router.get("/{identity_id}", response_model=IdentityDetail)
def get_identity(identity_id: str, svc: IdentityService = Depends(_get_service)):
    identity = svc.get_by_id(identity_id)
    if not identity:
        raise HTTPException(status_code=404, detail="Identity not found")

    detail = svc.get_detail(identity)

    out = IdentityDetail.model_validate(identity)
    out.permissions = [PermissionSummary.model_validate(p) for p in identity.permissions]
    out.permission_count = detail["permission_count"]
    out.stale_permission_count = detail["stale_permission_count"]
    out.wildcard_permission_count = detail["wildcard_permission_count"]
    out.blast_radius_score = detail["blast_radius_score"]
    out.recent_event_count = detail["recent_event_count"]
    out.failed_event_count_24h = detail["failed_event_count_24h"]
    out.remediation_count = detail["remediation_count"]
    return out


@router.post("/{identity_id}/refresh-score", response_model=IdentityOut)
def refresh_score(identity_id: str, svc: IdentityService = Depends(_get_service)):
    identity = svc.get_by_id(identity_id)
    if not identity:
        raise HTTPException(status_code=404, detail="Identity not found")
    updated = svc.refresh_risk_score(identity)
    return IdentityOut.model_validate(updated)


@router.get("/{identity_id}/graph")
def get_identity_graph(identity_id: str, db: Session = Depends(get_db)):
    graph = get_graph_service()
    br = graph.compute_blast_radius(identity_id)
    return br.graph_data
