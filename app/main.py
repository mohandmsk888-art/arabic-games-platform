import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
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
    version="0.4.0",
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


@app.get("/api/trivia/categories", tags=["بنك المعلومات"])
async def list_trivia_categories() -> dict:
    try:
        pool = await get_database_pool()
        rows = await pool.fetch(
            """
            SELECT slug, name_ar
            FROM trivia_categories
            WHERE is_active = TRUE
            ORDER BY sort_order, id
            """
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Trivia categories are temporarily unavailable") from exc
    return {"categories": [dict(row) for row in rows]}


@app.get("/api/trivia/questions", tags=["بنك المعلومات"])
async def list_trivia_questions(
    limit: int = Query(default=10, ge=1, le=50),
    category: str | None = Query(default=None, min_length=1, max_length=80),
    difficulty: str | None = Query(default=None, pattern="^(easy|medium|hard)$"),
) -> dict:
    try:
        pool = await get_database_pool()
        rows = await pool.fetch(
            """
            SELECT q.id, q.question_text, q.options, q.correct_option,
                   q.explanation, q.difficulty, c.slug AS category_slug,
                   c.name_ar AS category_name
            FROM trivia_questions AS q
            JOIN trivia_categories AS c ON c.id = q.category_id
            WHERE q.is_published = TRUE
              AND c.is_active = TRUE
              AND ($2::text IS NULL OR c.slug = $2)
              AND ($3::text IS NULL OR q.difficulty = $3)
            ORDER BY RANDOM()
            LIMIT $1
            """,
            limit,
            category,
            difficulty,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Trivia questions are temporarily unavailable") from exc

    questions = []
    for row in rows:
        item = dict(row)
        options = item["options"]
        item["options"] = json.loads(options) if isinstance(options, str) else options
        questions.append(item)
    return {"questions": questions, "count": len(questions)}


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
