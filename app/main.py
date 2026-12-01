import json
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

import asyncpg
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.core.config import settings
from app.db import close_database, connect_database, database_is_ready, get_database_pool
from app.services.telegram_webapp import validate_telegram_init_data
from app.services.trivia_practice import create_practice_credentials, verify_practice_token
from app.services.crossword_practice import CROSSWORD_PUZZLE, evaluate_crossword


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(_: FastAPI):
    await connect_database(settings.database_url)
    yield
    await close_database()


app = FastAPI(
    title="منصة الألعاب العربية",
    description="واجهات الخادم لمنصة الألعاب العربية",
    version="0.5.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


class TriviaAnswer(BaseModel):
    question_id: int
    selected_option: int | None = Field(default=None, ge=0, le=3)


class CrosswordSubmission(BaseModel):
    cells: dict[str, str] = Field(default_factory=dict, max_length=9)


@app.get("/", include_in_schema=False)
async def home() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


async def verified_mini_app_user(
    init_data: str | None,
    pool: asyncpg.Pool,
) -> dict:
    if not settings.telegram_bot_token:
        raise HTTPException(status_code=503, detail="Telegram authentication is not configured")
    try:
        user = validate_telegram_init_data(init_data or "", settings.telegram_bot_token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="افتح اللعبة من داخل بوت تيليجرام ثم حاول مجدداً.") from exc

    await pool.execute(
        """INSERT INTO app_users (id, username, first_name, language_code)
           VALUES ($1, $2, $3, COALESCE($4, 'ar'))
           ON CONFLICT (id) DO UPDATE SET
             username = EXCLUDED.username,
             first_name = EXCLUDED.first_name,
             language_code = EXCLUDED.language_code,
             updated_at = NOW()""",
        user["id"],
        user.get("username"),
        user.get("first_name"),
        user.get("language_code"),
    )

    is_banned = await pool.fetchval(
        "SELECT is_banned FROM app_users WHERE id = $1", user["id"]
    )
    if is_banned:
        raise HTTPException(status_code=403, detail="تم إيقاف حسابك عن استخدام المنصة.")

    channels = await pool.fetch(
        "SELECT id, telegram_chat_id FROM channels WHERE is_active = TRUE ORDER BY id"
    )
    if channels:
        bot = Bot(token=settings.telegram_bot_token)
        try:
            for channel in channels:
                try:
                    member = await bot.get_chat_member(
                        chat_id=channel["telegram_chat_id"], user_id=user["id"]
                    )
                except TelegramBadRequest as exc:
                    raise HTTPException(
                        status_code=403,
                        detail="يجب الاشتراك في جميع قنوات المنصة قبل اللعب.",
                    ) from exc
                except Exception as exc:
                    raise HTTPException(
                        status_code=503,
                        detail="تعذر التحقق من اشتراكك حالياً. حاول مرة أخرى.",
                    ) from exc

                is_member = member.status in {"creator", "administrator", "member"} or bool(
                    getattr(member, "is_member", False)
                )
                await pool.execute(
                    """INSERT INTO user_channel_checks
                       (user_id, channel_id, is_member, checked_at)
                       VALUES ($1, $2, $3, NOW())
                       ON CONFLICT (user_id, channel_id) DO UPDATE
                       SET is_member = EXCLUDED.is_member, checked_at = NOW()""",
                    user["id"],
                    channel["id"],
                    is_member,
                )
                if not is_member:
                    raise HTTPException(
                        status_code=403,
                        detail="يجب الاشتراك في جميع قنوات المنصة قبل اللعب.",
                    )
        finally:
            await bot.session.close()

    return user


def decode_options(options):
    return json.loads(options) if isinstance(options, str) else options


async def award_trivia_round(
    connection: asyncpg.Connection, session_id: UUID, user_id: int
) -> tuple[int, bool]:
    score = await connection.fetchval(
        "SELECT score FROM game_session_players WHERE session_id = $1 AND user_id = $2",
        session_id,
        user_id,
    )
    reward = await connection.fetchval(
        """INSERT INTO point_transactions (user_id, session_id, points, reason)
           VALUES ($1, $2, $3, 'trivia_round_reward')
           ON CONFLICT (session_id)
             WHERE session_id IS NOT NULL AND reason = 'trivia_round_reward'
           DO NOTHING
           RETURNING id""",
        user_id,
        session_id,
        score,
    )
    if reward is not None:
        await connection.execute(
            """UPDATE app_users
               SET total_points = total_points + $2,
                   season_points = season_points + CASE WHEN EXISTS (
                     SELECT 1 FROM seasons
                     WHERE is_active = TRUE AND NOW() BETWEEN starts_at AND ends_at
                   ) THEN $2 ELSE 0 END,
                   updated_at = NOW()
               WHERE id = $1""",
            user_id,
            score,
        )
    return score, reward is not None


@app.get("/api/games", tags=["الألعاب"])
async def list_games() -> dict:
    try:
        pool = await get_database_pool()
        rows = await pool.fetch(
            """SELECT slug, name_ar, description_ar
               FROM games WHERE is_active = TRUE ORDER BY sort_order, id"""
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Games service is temporarily unavailable") from exc
    return {"games": [dict(row) for row in rows]}


@app.get("/api/trivia/categories", tags=["بنك المعلومات"])
async def list_trivia_categories() -> dict:
    try:
        pool = await get_database_pool()
        rows = await pool.fetch(
            """SELECT slug, name_ar FROM trivia_categories
               WHERE is_active = TRUE ORDER BY sort_order, id"""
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
    """Public preview endpoint: never returns correct answers or explanations."""
    try:
        pool = await get_database_pool()
        rows = await pool.fetch(
            """SELECT q.id, q.question_text, q.options, q.difficulty,
                      c.slug AS category_slug, c.name_ar AS category_name
               FROM trivia_questions AS q
               JOIN trivia_categories AS c ON c.id = q.category_id
               WHERE q.is_published = TRUE AND c.is_active = TRUE
                 AND ($2::text IS NULL OR c.slug = $2)
                 AND ($3::text IS NULL OR q.difficulty = $3)
               ORDER BY RANDOM() LIMIT $1""",
            limit,
            category,
            difficulty,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Trivia questions are temporarily unavailable") from exc

    questions = []
    for row in rows:
        item = dict(row)
        item["options"] = decode_options(item["options"])
        questions.append(item)
    return {"questions": questions, "count": len(questions)}


@app.post("/api/trivia/practice/rounds", tags=["بنك المعلومات"])
async def start_trivia_practice_round() -> dict:
    """Start a persistent browser-only practice round; never creates official points."""
    pool = await get_database_pool()
    rows = await pool.fetch(
        """SELECT q.id, q.question_text, q.options, q.correct_option, q.explanation
           FROM trivia_questions q
           JOIN trivia_categories c ON c.id = q.category_id
           WHERE q.is_published = TRUE AND c.is_active = TRUE
           ORDER BY RANDOM() LIMIT 10"""
    )
    if len(rows) < 10:
        raise HTTPException(status_code=503, detail="لا تتوفر عشرة أسئلة منشورة لبدء الجولة.")

    questions = []
    for row in rows:
        item = dict(row)
        item["options"] = decode_options(item["options"])
        questions.append(item)

    session_id, access_token, token_hash = create_practice_credentials()
    async with pool.acquire() as connection:
        async with connection.transaction():
            await connection.execute(
                "DELETE FROM trivia_practice_sessions WHERE expires_at < NOW() - INTERVAL '1 day'"
            )
            await connection.execute(
                """INSERT INTO trivia_practice_sessions
                   (id, token_hash, total_questions, expires_at)
                   VALUES ($1, $2, $3, NOW() + INTERVAL '2 hours')""",
                session_id, token_hash, len(questions),
            )
            await connection.executemany(
                """INSERT INTO trivia_practice_session_questions
                   (session_id, question_id, position, question_text, options,
                    correct_option, explanation)
                   VALUES ($1, $2, $3, $4, $5::jsonb, $6, $7)""",
                [
                    (session_id, q["id"], i, q["question_text"],
                     json.dumps(q["options"], ensure_ascii=False),
                     q["correct_option"], q["explanation"] or "")
                    for i, q in enumerate(questions, 1)
                ],
            )

    return {
        "session_id": str(session_id),
        "access_token": access_token,
        "practice": True,
        "questions": [
            {"id": q["id"], "question_text": q["question_text"], "options": q["options"]}
            for q in questions
        ],
    }


@app.post("/api/trivia/practice/rounds/{session_id}/answer", tags=["بنك المعلومات"])
async def answer_trivia_practice_question(
    session_id: UUID,
    answer: TriviaAnswer,
    x_practice_token: str | None = Header(default=None),
) -> dict:
    if not x_practice_token:
        raise HTTPException(status_code=404, detail="انتهت صلاحية الجولة أو تعذر العثور عليها. ابدأ جولة جديدة.")
    pool = await get_database_pool()
    async with pool.acquire() as connection:
        async with connection.transaction():
            session = await connection.fetchrow(
                """SELECT token_hash, score, finished_at
                   FROM trivia_practice_sessions
                   WHERE id = $1 AND expires_at > NOW()
                   FOR UPDATE""",
                session_id,
            )
            if session is None or not verify_practice_token(x_practice_token, session["token_hash"]):
                raise HTTPException(status_code=404, detail="انتهت صلاحية الجولة أو تعذر العثور عليها. ابدأ جولة جديدة.")
            if session["finished_at"] is not None:
                raise HTTPException(status_code=409, detail="هذه الجولة منتهية بالفعل.")

            question = await connection.fetchrow(
                """SELECT options, correct_option, explanation, answered_at
                   FROM trivia_practice_session_questions
                   WHERE session_id = $1 AND question_id = $2
                   FOR UPDATE""",
                session_id, answer.question_id,
            )
            if question is None:
                raise HTTPException(status_code=404, detail="السؤال لا ينتمي إلى هذه الجولة.")
            if question["answered_at"] is not None:
                raise HTTPException(status_code=409, detail="تم إرسال إجابة هذا السؤال مسبقاً.")

            is_correct = answer.selected_option is not None and answer.selected_option == question["correct_option"]
            await connection.execute(
                """UPDATE trivia_practice_session_questions
                   SET selected_option = $3, is_correct = $4, answered_at = NOW()
                   WHERE session_id = $1 AND question_id = $2""",
                session_id, answer.question_id, answer.selected_option, is_correct,
            )
            score = session["score"] + (1 if is_correct else 0)
            await connection.execute(
                "UPDATE trivia_practice_sessions SET score = $2 WHERE id = $1",
                session_id, score,
            )
            remaining = await connection.fetchval(
                """SELECT COUNT(*) FROM trivia_practice_session_questions
                   WHERE session_id = $1 AND answered_at IS NULL""",
                session_id,
            )
            if remaining == 0:
                await connection.execute(
                    "UPDATE trivia_practice_sessions SET finished_at = NOW() WHERE id = $1",
                    session_id,
                )

            options = decode_options(question["options"])
            correct_option = question["correct_option"]

    return {
        "correct": is_correct,
        "correct_option": correct_option,
        "correct_answer": options[correct_option],
        "explanation": question["explanation"] or "",
        "score": score,
        "completed": remaining == 0,
        "remaining": remaining,
        "points_awarded": 0,
    }


@app.post("/api/trivia/practice/rounds/{session_id}/finish", tags=["بنك المعلومات"])
async def finish_trivia_practice_round(
    session_id: UUID,
    x_practice_token: str | None = Header(default=None),
) -> dict:
    if not x_practice_token:
        raise HTTPException(status_code=404, detail="انتهت صلاحية الجولة أو تعذر العثور عليها. ابدأ جولة جديدة.")
    pool = await get_database_pool()
    async with pool.acquire() as connection:
        async with connection.transaction():
            session = await connection.fetchrow(
                """SELECT token_hash, score, total_questions, finished_at
                   FROM trivia_practice_sessions
                   WHERE id = $1 AND expires_at > NOW()
                   FOR UPDATE""",
                session_id,
            )
            if session is None or not verify_practice_token(x_practice_token, session["token_hash"]):
                raise HTTPException(status_code=404, detail="انتهت صلاحية الجولة أو تعذر العثور عليها. ابدأ جولة جديدة.")
            if session["finished_at"] is None:
                await connection.execute(
                    "UPDATE trivia_practice_sessions SET finished_at = NOW() WHERE id = $1",
                    session_id,
                )
            answered = await connection.fetchval(
                """SELECT COUNT(*) FROM trivia_practice_session_questions
                   WHERE session_id = $1 AND answered_at IS NOT NULL""",
                session_id,
            )

    return {
        "score": session["score"],
        "total": session["total_questions"],
        "answered": answered,
        "completed": True,
        "points_awarded": 0,
    }


@app.post("/api/trivia/rounds", tags=["بنك المعلومات"])
async def start_trivia_round(
    x_telegram_init_data: str | None = Header(default=None),
) -> dict:
    pool = await get_database_pool()
    user = await verified_mini_app_user(x_telegram_init_data, pool)
    async with pool.acquire() as connection:
        async with connection.transaction():
            questions = await connection.fetch(
                """SELECT q.id, q.question_text, q.options
                   FROM trivia_questions q
                   JOIN trivia_categories c ON c.id = q.category_id
                   WHERE q.is_published = TRUE AND c.is_active = TRUE
                   ORDER BY RANDOM() LIMIT 10"""
            )
            if len(questions) < 10:
                raise HTTPException(status_code=503, detail="لا تتوفر عشرة أسئلة منشورة لبدء الجولة.")

            game_id = await connection.fetchval(
                "SELECT id FROM games WHERE slug = 'trivia' AND is_active = TRUE"
            )
            if game_id is None:
                raise HTTPException(status_code=503, detail="لعبة بنك المعلومات غير مفعّلة.")

            session_id = await connection.fetchval(
                """INSERT INTO game_sessions
                   (game_id, host_user_id, mode, status, started_at)
                   VALUES ($1, $2, 'solo_online', 'active', NOW())
                   RETURNING id""",
                game_id,
                user["id"],
            )
            await connection.execute(
                "INSERT INTO game_session_players (session_id, user_id) VALUES ($1, $2)",
                session_id,
                user["id"],
            )
            await connection.executemany(
                """INSERT INTO trivia_round_questions (session_id, question_id, position)
                   VALUES ($1, $2, $3)""",
                [(session_id, question["id"], index) for index, question in enumerate(questions, 1)],
            )

    return {
        "session_id": str(session_id),
        "questions": [
            {
                "id": question["id"],
                "question_text": question["question_text"],
                "options": decode_options(question["options"]),
            }
            for question in questions
        ],
    }


@app.post("/api/trivia/rounds/{session_id}/answer", tags=["بنك المعلومات"])
async def answer_trivia_question(
    session_id: UUID,
    answer: TriviaAnswer,
    x_telegram_init_data: str | None = Header(default=None),
) -> dict:
    pool = await get_database_pool()
    user = await verified_mini_app_user(x_telegram_init_data, pool)

    async with pool.acquire() as connection:
        async with connection.transaction():
            session = await connection.fetchrow(
                """SELECT gs.status, gs.host_user_id
                   FROM game_sessions gs
                   JOIN games g ON g.id = gs.game_id
                   WHERE gs.id = $1 AND g.slug = 'trivia'
                   FOR UPDATE OF gs""",
                session_id,
            )
            if session is None or session["host_user_id"] != user["id"]:
                raise HTTPException(status_code=404, detail="الجولة غير موجودة.")
            if session["status"] != "active":
                raise HTTPException(status_code=409, detail="هذه الجولة منتهية بالفعل.")

            question = await connection.fetchrow(
                """SELECT trq.answered_at, q.correct_option, q.explanation, q.options
                   FROM trivia_round_questions trq
                   JOIN trivia_questions q ON q.id = trq.question_id
                   WHERE trq.session_id = $1 AND trq.question_id = $2""",
                session_id,
                answer.question_id,
            )
            if question is None:
                raise HTTPException(status_code=404, detail="السؤال لا ينتمي إلى هذه الجولة.")
            if question["answered_at"] is not None:
                raise HTTPException(status_code=409, detail="تم إرسال إجابة هذا السؤال مسبقاً.")

            is_correct = (
                answer.selected_option is not None
                and answer.selected_option == question["correct_option"]
            )
            await connection.execute(
                """UPDATE trivia_round_questions
                   SET selected_option = $3, is_correct = $4, answered_at = NOW()
                   WHERE session_id = $1 AND question_id = $2""",
                session_id,
                answer.question_id,
                answer.selected_option,
                is_correct,
            )
            if is_correct:
                await connection.execute(
                    """UPDATE game_session_players SET score = score + 1
                       WHERE session_id = $1 AND user_id = $2""",
                    session_id,
                    user["id"],
                )

            remaining = await connection.fetchval(
                """SELECT COUNT(*) FROM trivia_round_questions
                   WHERE session_id = $1 AND answered_at IS NULL""",
                session_id,
            )
            completed = remaining == 0
            points_awarded = 0
            if completed:
                await connection.execute(
                    "UPDATE game_sessions SET status = 'completed', ended_at = NOW() WHERE id = $1",
                    session_id,
                )
                final_score, rewarded = await award_trivia_round(
                    connection, session_id, user["id"]
                )
                if rewarded:
                    points_awarded = final_score

            options = decode_options(question["options"])
            correct_option = question["correct_option"]
            current_score = await connection.fetchval(
                "SELECT score FROM game_session_players WHERE session_id = $1 AND user_id = $2",
                session_id,
                user["id"],
            )

    return {
        "correct": is_correct,
        "correct_option": correct_option,
        "correct_answer": options[correct_option],
        "explanation": question["explanation"] or "",
        "score": current_score,
        "completed": completed,
        "remaining": remaining,
        "points_awarded": points_awarded,
    }


@app.post("/api/trivia/rounds/{session_id}/finish", tags=["بنك المعلومات"])
async def finish_trivia_round(
    session_id: UUID,
    x_telegram_init_data: str | None = Header(default=None),
) -> dict:
    pool = await get_database_pool()
    user = await verified_mini_app_user(x_telegram_init_data, pool)
    async with pool.acquire() as connection:
        async with connection.transaction():
            session = await connection.fetchrow(
                """SELECT gs.status, gs.host_user_id
                   FROM game_sessions gs
                   JOIN games g ON g.id = gs.game_id
                   WHERE gs.id = $1 AND g.slug = 'trivia'
                   FOR UPDATE OF gs""",
                session_id,
            )
            if session is None or session["host_user_id"] != user["id"]:
                raise HTTPException(status_code=404, detail="الجولة غير موجودة.")
            if session["status"] == "active":
                await connection.execute(
                    """UPDATE trivia_round_questions
                       SET is_correct = FALSE, answered_at = NOW()
                       WHERE session_id = $1 AND answered_at IS NULL""",
                    session_id,
                )
                await connection.execute(
                    "UPDATE game_sessions SET status = 'completed', ended_at = NOW() WHERE id = $1",
                    session_id,
                )
                score, rewarded = await award_trivia_round(
                    connection, session_id, user["id"]
                )
                points_awarded = score if rewarded else 0
            else:
                score = await connection.fetchval(
                    "SELECT score FROM game_session_players WHERE session_id = $1 AND user_id = $2",
                    session_id,
                    user["id"],
                )
                points_awarded = 0

            total = await connection.fetchval(
                "SELECT COUNT(*) FROM trivia_round_questions WHERE session_id = $1",
                session_id,
            )
            answered = await connection.fetchval(
                """SELECT COUNT(*) FROM trivia_round_questions
                   WHERE session_id = $1 AND answered_at IS NOT NULL""",
                session_id,
            )

    return {
        "score": score,
        "total": total,
        "answered": answered,
        "completed": True,
        "points_awarded": points_awarded,
    }



@app.post("/api/crossword/practice/rounds", tags=["كلمات متقاطعة"])
async def start_crossword_practice_round() -> dict:
    """Create a browser-only crossword session; the answer key stays on the server."""
    pool = await get_database_pool()
    session_id, access_token, token_hash = create_practice_credentials()
    puzzle_json = json.dumps(CROSSWORD_PUZZLE, ensure_ascii=False)
    async with pool.acquire() as connection:
        async with connection.transaction():
            await connection.execute(
                "DELETE FROM crossword_practice_sessions WHERE expires_at < NOW() - INTERVAL '1 day'"
            )
            await connection.execute(
                """INSERT INTO crossword_practice_sessions
                   (id, token_hash, puzzle_data, expires_at)
                   VALUES ($1, $2, $3::jsonb, NOW() + INTERVAL '2 hours')""",
                session_id, token_hash, puzzle_json,
            )

    return {
        "session_id": str(session_id),
        "access_token": access_token,
        "practice": True,
        "puzzle": {
            "title": CROSSWORD_PUZZLE["title"],
            "size": CROSSWORD_PUZZLE["size"],
            "grid": [
                [None if cell is None else "" for cell in row]
                for row in CROSSWORD_PUZZLE["grid"]
            ],
            "clues": CROSSWORD_PUZZLE["clues"],
        },
    }


@app.post("/api/crossword/practice/rounds/{session_id}/submit", tags=["كلمات متقاطعة"])
async def submit_crossword_practice_round(
    session_id: UUID,
    submission: CrosswordSubmission,
    x_practice_token: str | None = Header(default=None),
) -> dict:
    if not x_practice_token:
        raise HTTPException(status_code=404, detail="انتهت صلاحية اللعبة أو تعذر العثور عليها. ابدأ من جديد.")
    pool = await get_database_pool()
    async with pool.acquire() as connection:
        async with connection.transaction():
            session = await connection.fetchrow(
                """SELECT token_hash, puzzle_data, score, completed_at
                   FROM crossword_practice_sessions
                   WHERE id = $1 AND expires_at > NOW()
                   FOR UPDATE""",
                session_id,
            )
            if session is None or not verify_practice_token(x_practice_token, session["token_hash"]):
                raise HTTPException(status_code=404, detail="انتهت صلاحية اللعبة أو تعذر العثور عليها. ابدأ من جديد.")
            if session["completed_at"] is not None:
                raise HTTPException(status_code=409, detail="لقد أكملت هذه الشبكة بالفعل.")

            puzzle = session["puzzle_data"]
            if isinstance(puzzle, str):
                puzzle = json.loads(puzzle)
            result = evaluate_crossword(submission.cells, puzzle)
            best_score = max(session["score"], result["score"])
            completed = result["completed"]
            await connection.execute(
                """UPDATE crossword_practice_sessions
                   SET score = $2, completed_at = CASE WHEN $3 THEN NOW() ELSE NULL END
                   WHERE id = $1""",
                session_id, best_score, completed,
            )

    return {
        **result,
        "score": best_score,
        "points_awarded": 0,
        "message": "أحسنت! أكملت الشبكة." if completed else "بعض الكلمات صحيحة. راجع الحروف المتقاطعة وحاول مجدداً.",
    }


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
