from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.db import close_database, connect_database, database_is_ready, get_database_pool


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(_: FastAPI):
    await connect_database(settings.database_url)
    yield
    await close_database()


app = FastAPI(
    title="منصة الألعاب العربية",
    description="واجهات الخادم لمنصة الألعاب العربية",
    version="0.3.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
async def home() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/games", tags=["الألعاب"])
async def list_games() -> dict:
    try:
        pool = await get_database_pool()
        rows = await pool.fetch(
            """
            SELECT slug, name_ar, description_ar
            FROM games
            WHERE is_active = TRUE
            ORDER BY sort_order, id
            """
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Games service is temporarily unavailable") from exc
    return {"games": [dict(row) for row in rows]}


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
