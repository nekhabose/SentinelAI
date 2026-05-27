from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import BehaviorEvent
from app.schemas.event import BehaviorEventOut, EventListResponse

router = APIRouter()


@router.get("/{identity_id}", response_model=EventListResponse)
def get_identity_events(
    identity_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = (
        db.query(BehaviorEvent)
        .filter(BehaviorEvent.identity_id == identity_id)
        .order_by(BehaviorEvent.timestamp.desc())
    )
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return EventListResponse(
        items=[BehaviorEventOut.model_validate(e) for e in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/recent/all")
def get_recent_events(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    events = (
        db.query(BehaviorEvent)
        .order_by(BehaviorEvent.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [BehaviorEventOut.model_validate(e) for e in events]
