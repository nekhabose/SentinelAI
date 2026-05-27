from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.config import get_settings
from app.database import init_db, SessionLocal
from app.routes import api_router
from app.utils.seeder import seed_database
from app.services.graph_service import get_graph_service
from app.models import Identity

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
        # Build in-memory identity graph
        identities = db.query(Identity).all()
        graph = get_graph_service()
        graph.rebuild(identities)
        print(f"[Startup] Graph built with {len(identities)} identities.")
    finally:
        db.close()
    yield
    # Shutdown (nothing to clean up for SQLite)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-native identity risk platform — continuously scores and enforces least-privilege across all identity types.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok", "version": settings.app_version}
