-- Migration 004: persistent standalone crossword practice sessions.
CREATE TABLE IF NOT EXISTS public.crossword_practice_sessions (
  id UUID PRIMARY KEY,
  token_hash BYTEA NOT NULL,
  puzzle_data JSONB NOT NULL,
  score SMALLINT NOT NULL DEFAULT 0 CHECK (score BETWEEN 0 AND 4),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  expires_at TIMESTAMPTZ NOT NULL,
  completed_at TIMESTAMPTZ,
  CHECK (expires_at > created_at)
);

CREATE INDEX IF NOT EXISTS idx_crossword_practice_sessions_expiry
  ON public.crossword_practice_sessions (expires_at);
