"""FastAPI entrypoint for the AI Financial Intelligence Platform."""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1 import (
    accounts,
    ai,
    analytics,
    anomalies,
    auth,
    categories,
    dashboard,
    forecast,
    imports,
    reports,
    risk,
    scenarios,
    settings as settings_route,
    transactions,
    users,
)
from app.config import settings
from app.db.init_db import init_db

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
log = logging.getLogger("afi")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if settings.SEED_DEMO_DATA:
        from app.scripts.seed_demo import seed_demo_user
        try:
            seed_demo_user()
            log.info("Demo data seeded.")
        except Exception as e:
            log.warning(f"Demo seed skipped: {e}")
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        lifespan=lifespan,
        description=(
            "AI Financial Intelligence Platform — server-rendered dashboard data, "
            "anomaly detection, forecasting, scenarios, reports and an AI assistant that "
            "answers questions based on YOUR transactions. Outputs are analytical insights "
            "and decision-support information. We do not provide regulated financial advice."
        ),
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.API_V1_PREFIX

    @app.get("/", tags=["root"])
    def root():
        return {
            "name": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "docs": "/docs",
            "api": settings.API_V1_PREFIX,
            "environment": settings.ENVIRONMENT,
        }

    @app.get("/health", tags=["root"])
    def health():
        return {"status": "ok", "env": settings.ENVIRONMENT}

    # Register v1 routers
    app.include_router(auth.router, prefix=prefix)
    app.include_router(users.router, prefix=prefix)
    app.include_router(accounts.router, prefix=prefix)
    app.include_router(categories.router, prefix=prefix)
    app.include_router(transactions.router, prefix=prefix)
    app.include_router(imports.router, prefix=prefix)
    app.include_router(dashboard.router, prefix=prefix)
    app.include_router(analytics.router, prefix=prefix)
    app.include_router(forecast.router, prefix=prefix)
    app.include_router(anomalies.router, prefix=prefix)
    app.include_router(risk.router, prefix=prefix)
    app.include_router(scenarios.router, prefix=prefix)
    app.include_router(reports.router, prefix=prefix)
    app.include_router(ai.router, prefix=prefix)
    app.include_router(settings_route.router, prefix=prefix)

    # Static files (reports PDF directory)
    static_dir = os.path.join(os.path.dirname(__file__), "static")
    os.makedirs(static_dir, exist_ok=True)
    os.makedirs(os.path.join(static_dir, "reports"), exist_ok=True)
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    return app


app = create_app()
