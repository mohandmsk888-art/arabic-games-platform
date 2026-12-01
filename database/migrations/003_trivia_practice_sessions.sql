-- Migration 003: persist standalone trivia practice sessions independently of official users and points.
CREATE TABLE IF NOT EXISTS public.trivia_practice_sessions (
  id UUID PRIMARY KEY,
  token_hash BYTEA NOT NULL,
  score INTEGER NOT NULL DEFAULT 0 CHECK (score >= 0),
  total_questions SMALLINT NOT NULL CHECK (total_questions BETWEEN 1 AND 50),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  expires_at TIMESTAMPTZ NOT NULL,
  finished_at TIMESTAMPTZ,
  CHECK (expires_at > created_at)
);

CREATE INDEX IF NOT EXISTS idx_trivia_practice_sessions_expiry
  ON public.trivia_practice_sessions (expires_at);

CREATE TABLE IF NOT EXISTS public.trivia_practice_session_questions (
  session_id UUID NOT NULL REFERENCES public.trivia_practice_sessions(id) ON DELETE CASCADE,
  question_id BIGINT NOT NULL REFERENCES public.trivia_questions(id),
  position SMALLINT NOT NULL CHECK (position BETWEEN 1 AND 50),
  question_text TEXT NOT NULL,
  options JSONB NOT NULL,
  correct_option SMALLINT NOT NULL CHECK (correct_option BETWEEN 0 AND 3),
  explanation TEXT NOT NULL DEFAULT '',
  selected_option SMALLINT CHECK (selected_option BETWEEN 0 AND 3),
  is_correct BOOLEAN,
  answered_at TIMESTAMPTZ,
  PRIMARY KEY (session_id, question_id),
  UNIQUE (session_id, position),
  CHECK (
    (answered_at IS NULL AND selected_option IS NULL AND is_correct IS NULL)
    OR
    (answered_at IS NOT NULL AND is_correct IS NOT NULL)
  )
);

CREATE INDEX IF NOT EXISTS idx_trivia_practice_questions_session_position
  ON public.trivia_practice_session_questions (session_id, position);
