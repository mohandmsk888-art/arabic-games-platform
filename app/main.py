from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.core.config import settings
from app.db import close_database, connect_database, database_is_ready


@asynccontextmanager
async def lifespan(_: FastAPI):
    await connect_database(settings.database_url)
    yield
    await close_database()


app = FastAPI(
    title="منصة الألعاب العربية",
    description="واجهات الخادم لمنصة الألعاب العربية",
    version="0.2.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["الصحة"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "arabic-games-platform"}


@app.get("/health/ready", tags=["الصحة"])
async def readiness_check() -> dict[str, str]:
    try:
        ready = await database_is_ready()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc
    if not ready:
        raise HTTPException(status_code=503, detail="DATABASE_URL is not configured")
    return {"status": "ready", "database": "connected"}
