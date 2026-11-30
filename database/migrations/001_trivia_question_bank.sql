-- Migration 001: database-backed trivia question bank.
-- Safe to re-run: tables/indexes use IF NOT EXISTS and seed rows use conflict checks.

CREATE TABLE IF NOT EXISTS public.trivia_categories (
  id SMALLSERIAL PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  name_ar TEXT NOT NULL,
  description_ar TEXT,
  sort_order SMALLINT NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.trivia_questions (
  id BIGSERIAL PRIMARY KEY,
  category_id SMALLINT NOT NULL REFERENCES public.trivia_categories(id),
  question_text TEXT NOT NULL,
  options JSONB NOT NULL,
  correct_option SMALLINT NOT NULL CHECK (correct_option BETWEEN 0 AND 3),
  explanation TEXT,
  difficulty TEXT NOT NULL DEFAULT 'easy' CHECK (difficulty IN ('easy', 'medium', 'hard')),
  source_reference TEXT,
  is_published BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CHECK (jsonb_typeof(options) = 'array' AND jsonb_array_length(options) = 4)
);

CREATE INDEX IF NOT EXISTS idx_trivia_questions_published_category_difficulty
  ON public.trivia_questions (category_id, difficulty, id)
  WHERE is_published = TRUE;

CREATE INDEX IF NOT EXISTS idx_trivia_questions_published_created
  ON public.trivia_questions (created_at DESC)
  WHERE is_published = TRUE;

INSERT INTO public.trivia_categories (slug, name_ar, sort_order) VALUES
  ('general', 'معلومات عامة', 1),
  ('geography', 'جغرافيا', 2),
  ('history', 'تاريخ', 3),
  ('science', 'علوم', 4),
  ('sports', 'رياضة', 5),
  ('islamic-culture', 'ثقافة إسلامية', 6),
  ('language', 'لغة وأدب', 7),
  ('technology', 'تقنية', 8)
ON CONFLICT (slug) DO NOTHING;

INSERT INTO public.trivia_questions
  (category_id, question_text, options, correct_option, difficulty, explanation, is_published)
SELECT c.id, q.question_text, q.options::jsonb, q.correct_option, q.difficulty, q.explanation, TRUE
FROM (VALUES
  ('geography', 'ما عاصمة جمهورية مصر العربية؟', '["الإسكندرية","القاهرة","الأقصر","أسوان"]', 1, 'easy', 'القاهرة هي عاصمة جمهورية مصر العربية.'),
  ('geography', 'كم عدد قارات العالم؟', '["خمس قارات","ست قارات","سبع قارات","ثماني قارات"]', 2, 'easy', 'المتعارف عليه في التقسيم الجغرافي الشائع سبع قارات.'),
  ('science', 'ما الكوكب المعروف بالكوكب الأحمر؟', '["الزهرة","المريخ","زحل","عطارد"]', 1, 'easy', 'يُعرف المريخ بالكوكب الأحمر بسبب أكاسيد الحديد على سطحه.'),
  ('geography', 'ما أكبر محيط على سطح الأرض؟', '["المحيط الأطلسي","المحيط الهندي","المحيط المتجمد","المحيط الهادئ"]', 3, 'easy', 'المحيط الهادئ هو أكبر محيطات الأرض.'),
  ('general', 'كم عدد أضلاع الشكل السداسي؟', '["خمسة","ستة","سبعة","ثمانية"]', 1, 'easy', 'الشكل السداسي له ستة أضلاع.'),
  ('general', 'ما الحيوان المعروف بلقب سفينة الصحراء؟', '["الحصان","الفيل","الجمل","الغزال"]', 2, 'easy', 'الجمل يُعرف بسفينة الصحراء لقدرته على التكيف مع البيئة الصحراوية.'),
  ('language', 'ما اللغة الرسمية في البرازيل؟', '["الإسبانية","البرتغالية","الفرنسية","الإنجليزية"]', 1, 'easy', 'اللغة البرتغالية هي اللغة الرسمية في البرازيل.'),
  ('science', 'أي عضو يضخ الدم في جسم الإنسان؟', '["الرئة","الكبد","القلب","الكلى"]', 2, 'easy', 'القلب يضخ الدم إلى أنحاء الجسم.'),
  ('general', 'ما ناتج 9 × 7؟', '["56","63","72","69"]', 1, 'easy', 'تسعة في سبعة تساوي ثلاثة وستين.'),
  ('general', 'في أي اتجاه تشرق الشمس؟', '["الغرب","الشمال","الجنوب","الشرق"]', 3, 'easy', 'تشرق الشمس ظاهرياً من جهة الشرق.'),
  ('history', 'ما الحضارة التي بنت الأهرامات في الجيزة؟', '["الحضارة الرومانية","الحضارة المصرية القديمة","الحضارة الإغريقية","الحضارة الفارسية"]', 1, 'easy', 'بُنيت أهرامات الجيزة في عهد ملوك من مصر القديمة.'),
  ('science', 'ما الغاز الذي تحتاجه النباتات غالباً لعملية البناء الضوئي؟', '["الأكسجين","النيتروجين","ثاني أكسيد الكربون","الهيدروجين"]', 2, 'medium', 'تمتص النباتات ثاني أكسيد الكربون وتستخدمه في البناء الضوئي.')
) AS q(category_slug, question_text, options, correct_option, difficulty, explanation)
JOIN public.trivia_categories c ON c.slug = q.category_slug
WHERE NOT EXISTS (
  SELECT 1 FROM public.trivia_questions existing
  WHERE existing.question_text = q.question_text
);
