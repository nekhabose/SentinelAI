from fastapi import APIRouter
from .identities import router as identities_router
from .risk import router as risk_router
from .events import router as events_router
from .remediation import router as remediation_router

api_router = APIRouter()
api_router.include_router(identities_router, prefix="/identities", tags=["Identities"])
api_router.include_router(risk_router, prefix="/risk", tags=["Risk"])
api_router.include_router(events_router, prefix="/events", tags=["Events"])
api_router.include_router(remediation_router, prefix="/remediation", tags=["Remediation"])
