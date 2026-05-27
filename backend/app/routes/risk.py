from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.risk import DashboardStats
from app.services.identity_service import IdentityService

router = APIRouter()


def _get_service(db: Session = Depends(get_db)) -> IdentityService:
    return IdentityService(db)


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(svc: IdentityService = Depends(_get_service)):
    return svc.get_dashboard_stats()


@router.post("/refresh-all")
def refresh_all_scores(svc: IdentityService = Depends(_get_service)):
    count = svc.refresh_all_scores()
    return {"message": f"Refreshed risk scores for {count} identities."}
