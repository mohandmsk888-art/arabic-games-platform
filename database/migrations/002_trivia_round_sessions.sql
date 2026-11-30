-- Migration 002: persist server-authoritative trivia rounds and prevent duplicate rewards.
CREATE TABLE IF NOT EXISTS public.trivia_round_questions (
  session_id UUID NOT NULL REFERENCES public.game_sessions(id) ON DELETE CASCADE,
  question_id BIGINT NOT NULL REFERENCES public.trivia_questions(id),
  position SMALLINT NOT NULL CHECK (position BETWEEN 1 AND 50),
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
CREATE INDEX IF NOT EXISTS idx_trivia_round_questions_session_position
  ON public.trivia_round_questions (session_id, position);
CREATE UNIQUE INDEX IF NOT EXISTS idx_point_transactions_trivia_round_reward
  ON public.point_transactions (session_id)
  WHERE session_id IS NOT NULL AND reason = 'trivia_round_reward';
