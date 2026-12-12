"""
Supabase client bootstrap.

Supabase is a hosted PostgreSQL database fronted by PostgREST. The store
layer talks to it through the official ``supabase-py`` client, which issues
REST calls to your project URL using an API key.

Enables the Supabase backend when:
  * DB_BACKEND=supabase (explicit), or
  * DB_BACKEND=auto AND SUPABASE_URL + a key are set AND the SDK imports.

Otherwise the app silently falls back to local SQLite — so the project runs
with zero cloud configuration for development.
"""
from app.core.config import settings

_client = None
_enabled = None  # None = not checked yet


def _api_key() -> str:
    """The key used to authenticate with PostgREST.

    Prefer the service-role key on the server: it bypasses Row Level Security
    so the backend can read/write every table. Fall back to the anon/public
    key (which then requires RLS policies — see supabase/schema.sql).
    """
    return settings.SUPABASE_SERVICE_KEY or settings.SUPABASE_KEY


def _try_init():
    """Create a Supabase client. Returns the client or None."""
    global _client

    if settings.DB_BACKEND == "sqlite":
        return None

    url = settings.SUPABASE_URL
    key = _api_key()
    if not url or not key:
        if settings.DB_BACKEND == "supabase":
            raise RuntimeError(
                "SUPABASE_URL and SUPABASE_KEY (or SUPABASE_SERVICE_KEY) must be "
                "set in .env when DB_BACKEND=supabase."
            )
        return None

    try:
        from supabase import create_client
    except ImportError:
        if settings.DB_BACKEND == "supabase":
            raise RuntimeError(
                "supabase is not installed. Run: pip install 'supabase>=2'"
            )
        return None

    try:
        _client = create_client(url, key)
        return _client
    except Exception:
        # auto mode: bad/missing config -> stay local
        if settings.DB_BACKEND == "supabase":
            raise
        return None


def is_supabase() -> bool:
    """True when the Supabase backend is active (cached after first check)."""
    global _enabled
    if _enabled is None:
        _enabled = _try_init() is not None
    return _enabled


def get_sb():
    """Return the Supabase client (raises if the backend is not enabled)."""
    if not is_supabase():
        raise RuntimeError(
            "Supabase backend is not enabled "
            "(check DB_BACKEND / SUPABASE_URL / SUPABASE_KEY)."
        )
    return _client
