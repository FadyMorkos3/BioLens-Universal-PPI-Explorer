CREATE TABLE IF NOT EXISTS public.users (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower ON public.users (lower(email));

CREATE TABLE IF NOT EXISTS public.analyses (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    condition TEXT NOT NULL,
    created_at TEXT NOT NULL,
    organism TEXT NOT NULL,
    genes_json TEXT NOT NULL,
    config_json TEXT NOT NULL,
    results_json TEXT NOT NULL,
    user_id TEXT REFERENCES public.users(id)
);

ALTER TABLE public.analyses
    ADD COLUMN IF NOT EXISTS user_id TEXT REFERENCES public.users(id);

CREATE TABLE IF NOT EXISTS public.sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS public.research_datasets (
    id TEXT PRIMARY KEY,
    analysis_id TEXT NOT NULL REFERENCES public.analyses(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    source TEXT NOT NULL,
    created_at TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    rows_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_analyses_owner_date
    ON public.analyses(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_expiry
    ON public.sessions(expires_at);
CREATE INDEX IF NOT EXISTS idx_research_data_owner
    ON public.research_datasets(user_id, analysis_id, created_at DESC);

ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.research_datasets ENABLE ROW LEVEL SECURITY;
