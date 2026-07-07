"""
FastAPI application entry point.

CORS is configured to allow the Next.js dev server (localhost:3000) and any
additional origins specified in ALLOWED_ORIGINS environment variable.
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes.mto import router as mto_router

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Isometric MTO Generator API",
    description=(
        "Backend API for the Piping Isometric Drawing → Material Take-Off Generator. "
        "Accepts isometric drawings (PNG, JPEG, PDF) and uses Google Gemini vision AI "
        "to extract a structured Material Take-Off (MTO)."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ---------------------------------------------------------------------------
# CORS — allow the Next.js dev server to call this API
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(mto_router)


@app.get("/", include_in_schema=False)
async def root() -> dict:
    return {
        "message": "Isometric MTO Generator API",
        "docs": "/docs",
        "health": "/api/health",
    }
