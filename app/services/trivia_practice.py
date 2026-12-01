"""Credential helpers for persistent standalone trivia practice sessions."""
import hashlib
import secrets
from hmac import compare_digest
from uuid import uuid4


def create_practice_credentials():
    """Return a new session UUID, bearer token, and SHA-256 token digest."""
    session_id = uuid4()
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).digest()
    return session_id, token, token_hash


def verify_practice_token(token: str, stored_hash: bytes) -> bool:
    """Compare token digests in constant time."""
    supplied_hash = hashlib.sha256(token.encode("utf-8")).digest()
    return compare_digest(stored_hash, supplied_hash)
