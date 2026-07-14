"""
Issue Tracking System — FastAPI Application Entry Point
=======================================================

Run with:
    uvicorn app.main:app --reload

Swagger UI: http://127.0.0.1:8000/docs
ReDoc:       http://127.0.0.1:8000/redoc
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine

# Import all models so SQLAlchemy can register them before create_all
from app.models import (  # noqa: F401
    User,
    Profile,
    Project,
    Issue,
    Comment,
    PasswordResetToken,
)

# Route modules
from app.routes.auth import router as auth_router
from app.routes.users import router as users_router
from app.routes.profile import router as profile_router
from app.routes.projects import router as projects_router
from app.routes.issues import router as issues_router
from app.routes.comments import router as comments_router


# ─────────────────────────────────────────────────────────────────────────────
# Create tables on startup (dev mode — use Alembic in production)
# ─────────────────────────────────────────────────────────────────────────────
Base.metadata.create_all(bind=engine)


# ─────────────────────────────────────────────────────────────────────────────
# App factory
# ─────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=(
        "A production-ready Issue Tracking System REST API built with FastAPI. "
        "Supports role-based access for Admins, Managers, and Developers. "
        "Features JWT authentication, project management, issue lifecycle tracking, "
        "and threaded comments."
    ),
    version="1.0.0",
    contact={
        "name": "Support",
        "email": "support@example.com",
    },
    license_info={
        "name": "MIT",
    },
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


# ─────────────────────────────────────────────────────────────────────────────
# Middleware
# ─────────────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────────────────────
# Routers  (all under /api/v1)
# ─────────────────────────────────────────────────────────────────────────────

API_V1_PREFIX = "/api/v1"

app.include_router(auth_router,     prefix=API_V1_PREFIX)
app.include_router(users_router,    prefix=API_V1_PREFIX)
app.include_router(profile_router,  prefix=API_V1_PREFIX)
app.include_router(projects_router, prefix=API_V1_PREFIX)
app.include_router(issues_router,   prefix=API_V1_PREFIX)
app.include_router(comments_router, prefix=API_V1_PREFIX)


# ─────────────────────────────────────────────────────────────────────────────
# Health-check endpoint
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"], summary="Health check")
def health_check():
    """Returns basic API status."""
    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "version": "1.0.0",
        "docs": "/docs",
    }
