"""Application configuration via environment variables."""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings loaded from environment / .env."""

    APP_NAME: str = "Smart Library Management System"
    API_V1_PREFIX: str = "/api/v1"

    # --- Environment ----------------------------------------------------
    # "development" | "production". Used to relax/strict some defaults.
    ENV: str = "development"

    # --- CORS -----------------------------------------------------------
    # Comma-separated list of allowed front-end origins, or "*" for any.
    # In production set this to your real front-end URL(s), e.g.
    #   CORS_ORIGINS=https://library.example.com,http://localhost:5173
    CORS_ORIGINS: str = "*"

    # --- Database -------------------------------------------------------
    # Which backend the store layer uses:
    #   sqlite      -> local file (default, zero config)
    #   supabase    -> Supabase (hosted PostgreSQL + PostgREST)
    #   auto        -> supabase if SUPABASE_URL + a key are set, else sqlite
    # For a self-hosted PostgreSQL (e.g. AWS RDS) instead, keep DB_BACKEND=sqlite
    # and set DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/library
    # Local default keeps the SQLite file in the project root (see .env.example
    # for the Docker/volume-friendly path: sqlite:///./data/library.db).
    DATABASE_URL: str = "sqlite:///./library.db"
    DB_BACKEND: str = "auto"

    # --- Supabase (cloud database) -------------------------------------
    SUPABASE_URL: str = ""           # e.g. https://abcdefgh.supabase.co
    SUPABASE_KEY: str = ""           # anon / public API key
    SUPABASE_SERVICE_KEY: str = ""   # service_role key — recommended for the backend
    SUPABASE_DB_URL: str = ""        # Postgres connection string (used by setup scripts)

    # --- Auth / JWT -----------------------------------------------------
    SECRET_KEY: str = "CHANGE_ME_in_production_use_a_long_random_string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # --- Fine rules ----------------------------------------------------
    FINE_PER_DAY_RUPEES: int = 5
    LOAN_PERIOD_DAYS: int = 14
    MAX_BOOKS_PER_STUDENT: int = 3

    # --- QR codes ------------------------------------------------------
    QR_DIR: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "qr")

    # --- Storage (digital books) --------------------------------------
    # In production this maps to an S3 bucket. Locally a folder is fine.
    DIGITAL_BOOKS_DIR: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "books")

    # --- AWS Cloud Config ---------------------------------------------
    # When AWS_REGION + S3_BUCKET are set, digital book storage uses S3.
    # When DATABASE_URL points to PostgreSQL, the DB uses RDS.
    # When left blank, everything runs locally with zero cloud dependency.
    AWS_REGION: str = ""                    # e.g. ap-south-1
    S3_BUCKET: str = ""                      # e.g. smart-library-books
    AWS_ACCESS_KEY_ID: str = ""              # leave blank to use IAM role on EC2
    AWS_SECRET_ACCESS_KEY: str = ""
    EC2_INSTANCE_ID: str = ""               # set to show instance info in /health

    # `extra="ignore"` is important: it means unrelated variables in `.env`
    # or the shell environment (e.g. VITE_* keys, a Prisma DIRECT_URL block,
    # CI secrets) are ignored instead of crashing startup with a
    # "Extra inputs are not permitted" ValidationError.
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
