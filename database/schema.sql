-- Baseline schema for a fresh PostgreSQL database.
-- Safe to re-run: CREATE TABLE / INDEX IF NOT EXISTS and idempotent seed inserts.
-- The connected Neon database already has these tables; this file is a source-controlled reference.

CREATE TABLE IF NOT EXISTS public.app_users (
  id BIGINT PRIMARY KEY,
  username TEXT,
  first_name TEXT,
  language_code TEXT NOT NULL DEFAULT 'ar',
  total_points BIGINT NOT NULL DEFAULT 0 CHECK (total_points >= 0),
  season_points BIGINT NOT NULL DEFAULT 0 CHECK (season_points >= 0),
  is_banned BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_users_total_points ON public.app_users (total_points DESC);
CREATE INDEX IF NOT EXISTS idx_users_season_points ON public.app_users (season_points DESC);

CREATE TABLE IF NOT EXISTS public.games (
  id SMALLSERIAL PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  name_ar TEXT NOT NULL,
  description_ar TEXT,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  sort_order SMALLINT NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.channels (
  id BIGSERIAL PRIMARY KEY,
  title TEXT NOT NULL,
  telegram_chat_id BIGINT NOT NULL UNIQUE,
  invite_url TEXT NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_channels_active ON public.channels (is_active);

CREATE TABLE IF NOT EXISTS public.badges (
  id SMALLSERIAL PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  name_ar TEXT NOT NULL,
  description_ar TEXT
);

CREATE TABLE IF NOT EXISTS public.seasons (
  id BIGSERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  starts_at TIMESTAMPTZ NOT NULL,
  ends_at TIMESTAMPTZ NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT FALSE,
  CHECK (ends_at > starts_at)
);

CREATE TABLE IF NOT EXISTS public.app_settings (
  key TEXT PRIMARY KEY,
  value JSONB NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.game_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  game_id SMALLINT NOT NULL REFERENCES public.games(id),
  host_user_id BIGINT NOT NULL REFERENCES public.app_users(id),
  mode TEXT NOT NULL CHECK (mode IN ('solo_online', 'global_online', 'local_online')),
  status TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'active', 'completed', 'cancelled')),
  is_private BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  started_at TIMESTAMPTZ,
  ended_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_game_sessions_status_created ON public.game_sessions (status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_game_sessions_game_mode ON public.game_sessions (game_id, mode);

CREATE TABLE IF NOT EXISTS public.game_session_players (
  session_id UUID NOT NULL REFERENCES public.game_sessions(id) ON DELETE CASCADE,
  user_id BIGINT NOT NULL REFERENCES public.app_users(id) ON DELETE CASCADE,
  score INTEGER NOT NULL DEFAULT 0,
  joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (session_id, user_id)
);

CREATE TABLE IF NOT EXISTS public.admin_users (
  telegram_user_id BIGINT PRIMARY KEY REFERENCES public.app_users(id) ON DELETE CASCADE,
  role TEXT NOT NULL DEFAULT 'admin' CHECK (role IN ('owner', 'admin', 'moderator')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.point_transactions (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES public.app_users(id) ON DELETE CASCADE,
  session_id UUID REFERENCES public.game_sessions(id) ON DELETE SET NULL,
  points INTEGER NOT NULL,
  reason TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_point_transactions_user_created ON public.point_transactions (user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.user_badges (
  user_id BIGINT NOT NULL REFERENCES public.app_users(id) ON DELETE CASCADE,
  badge_id SMALLINT NOT NULL REFERENCES public.badges(id) ON DELETE CASCADE,
  awarded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (user_id, badge_id)
);

CREATE TABLE IF NOT EXISTS public.user_channel_checks (
  user_id BIGINT NOT NULL REFERENCES public.app_users(id) ON DELETE CASCADE,
  channel_id BIGINT NOT NULL REFERENCES public.channels(id) ON DELETE CASCADE,
  is_member BOOLEAN NOT NULL DEFAULT FALSE,
  checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (user_id, channel_id)
);

INSERT INTO public.games (slug, name_ar, sort_order) VALUES
  ('trivia', 'بنك المعلومات', 1),
  ('crossword', 'كلمات متقاطعة', 2),
  ('categories', 'اسم حيوان جماد', 3),
  ('fast-category', 'فئة السريع', 4),
  ('word-chain', 'سلسلة الكلمات', 5),
  ('guess-description', 'خمّن من الوصف', 6),
  ('letter-battle', 'معركة الحروف', 7),
  ('quick-rounds', 'الجولات السريعة', 8)
ON CONFLICT (slug) DO NOTHING;


-- Standalone trivia practice sessions are separate from official users and points.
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
