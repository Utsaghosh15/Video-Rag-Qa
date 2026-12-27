"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import get_settings
from api.routes import ask, frames, status, summary, upload
from db.indexes import ensure_indexes

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create Mongo indexes and the Qdrant collection on startup."""
    try:
        ensure_indexes()
    except Exception:
        # Allow the API to boot even if Mongo/Qdrant are not reachable yet.
        pass
    yield


app = FastAPI(
    title="VidAI API",
    description="Upload a video, approve a summary, then ask questions with timestamps.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, tags=["upload"])
app.include_router(status.router, tags=["status"])
app.include_router(summary.router, tags=["summary"])
app.include_router(ask.router, tags=["ask"])
app.include_router(frames.router, tags=["frames"])


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe for the API process."""
    return {"status": "ok"}
