"""FastAPI application entrypoint."""
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.db.init_db import init_db
from app.api.routers import auth, students, books, issues, reservations, fines, notifications, smart, digital_books


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Cloud-native Smart Library Management System — FastAPI + SQLAlchemy + ML recommendations.",
    lifespan=lifespan,
)

# CORS: honour CORS_ORIGINS from the environment. A wildcard origin cannot be
# combined with credentials (browsers reject it), so credentials are only
# enabled when explicit origins are configured.
_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
_allow_all = "*" in _origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins or ["*"],
    allow_credentials=not _allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static (QR images, digital books)
os.makedirs(settings.QR_DIR, exist_ok=True)
os.makedirs(settings.DIGITAL_BOOKS_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")

# Register routers
for r in (auth.router, students.router, books.router, issues.router,
          reservations.router, fines.router, notifications.router, smart.router,
          digital_books.router):
    app.include_router(r, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["root"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/docs",
        "api_prefix": settings.API_V1_PREFIX,
    }


@app.get("/health", tags=["root"])
def health():
    """Health check with cloud deployment info — useful for monitoring."""
    from app.services.storage import is_cloud_storage
    from app.db.supabase_client import is_supabase
    if is_supabase():
        db_type = "supabase (postgres)"
    elif not settings.DATABASE_URL.startswith("sqlite"):
        db_type = "postgresql (RDS)"
    else:
        db_type = "sqlite (local)"
    return {
        "status": "ok",
        "database": db_type,
        "storage": "s3" if is_cloud_storage() else "local",
        "supabase_url": settings.SUPABASE_URL or None,
        "aws_region": settings.AWS_REGION or None,
        "s3_bucket": settings.S3_BUCKET or None,
        "ec2_instance": settings.EC2_INSTANCE_ID or None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
