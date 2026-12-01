"""Temporary server-side practice rounds for the standalone web preview.

Practice sessions are intentionally separate from official game_sessions and points.
State is process-local for the initial single-process preview; use persistent storage
before running multiple workers or treating practice sessions as production accounts.
"""
import hashlib
import secrets
import time
from hmac import compare_digest
from uuid import UUID, uuid4


SESSION_TTL_SECONDS = 2 * 60 * 60
MAX_SESSIONS = 5000
_sessions: dict[UUID, dict] = {}


def _purge_expired(now: float) -> None:
    expired = [
        session_id for session_id, session in _sessions.items()
        if session["expires_at"] <= now
    ]
    for session_id in expired:
        _sessions.pop(session_id, None)


def create_practice_session(questions: list[dict]) -> tuple[UUID, str]:
    now = time.time()
    _purge_expired(now)
    if len(_sessions) >= MAX_SESSIONS:
        oldest = min(_sessions, key=lambda key: _sessions[key]["created_at"])
        _sessions.pop(oldest, None)

    session_id = uuid4()
    token = secrets.token_urlsafe(32)
    _sessions[session_id] = {
        "token_hash": hashlib.sha256(token.encode()).digest(),
        "created_at": now,
        "expires_at": now + SESSION_TTL_SECONDS,
        "questions": {
            row["id"]: {
                "correct_option": row["correct_option"],
                "options": row["options"],
                "explanation": row["explanation"] or "",
                "answered": False,
                "correct": False,
            }
            for row in questions
        },
        "score": 0,
        "finished": False,
    }
    return session_id, token


def get_practice_session(session_id: UUID, token: str) -> dict | None:
    now = time.time()
    session = _sessions.get(session_id)
    if session is None or session["expires_at"] <= now:
        _sessions.pop(session_id, None)
        return None
    supplied = hashlib.sha256(token.encode()).digest()
    if not compare_digest(session["token_hash"], supplied):
        return None
    return session


def answer_practice_question(session: dict, question_id: int, selected_option: int | None) -> dict:
    if session["finished"]:
        raise ValueError("هذه الجولة منتهية بالفعل.")
    question = session["questions"].get(question_id)
    if question is None:
        raise KeyError("السؤال لا ينتمي إلى هذه الجولة.")
    if question["answered"]:
        raise ValueError("تم إرسال إجابة هذا السؤال مسبقاً.")

    is_correct = selected_option is not None and selected_option == question["correct_option"]
    question["answered"] = True
    question["correct"] = is_correct
    if is_correct:
        session["score"] += 1

    options = question["options"]
    return {
        "correct": is_correct,
        "correct_option": question["correct_option"],
        "correct_answer": options[question["correct_option"]],
        "explanation": question["explanation"],
        "score": session["score"],
        "completed": all(item["answered"] for item in session["questions"].values()),
        "remaining": sum(not item["answered"] for item in session["questions"].values()),
        "points_awarded": 0,
    }


def finish_practice_session(session: dict) -> dict:
    session["finished"] = True
    for question in session["questions"].values():
        question["answered"] = True
    return {
        "score": session["score"],
        "total": len(session["questions"]),
        "answered": sum(item["answered"] for item in session["questions"].values()),
        "completed": True,
        "points_awarded": 0,
    }
