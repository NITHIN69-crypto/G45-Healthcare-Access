"""FastAPI application factory."""
from fastapi import FastAPI,Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import sqlite3

from backend.app.api.routes import clusters,dashboard,datasets,districts,evaluation,experiments,health,interventions,pipeline,reports
from backend.app.core.config import settings
from backend.app.core.logging import configure_logging
from backend.app.database.connection import initialize_database


def create_app() -> FastAPI:
    configure_logging()
    @asynccontextmanager
    async def lifespan(app):
        initialize_database()
        yield
    app=FastAPI(title=settings.app_name,version=settings.app_version,description="Aggregate research API for a provisional NSS80 healthcare-access barrier LCA. Internal validation is not external validation.",openapi_url="/openapi.json",docs_url="/docs",redoc_url="/redoc",lifespan=lifespan)
    app.add_middleware(CORSMiddleware,allow_origins=list(settings.cors_origins),allow_credentials=False,allow_methods=["GET","OPTIONS"],allow_headers=["Content-Type","X-API-Key"])
    @app.exception_handler(sqlite3.Error)
    async def database_error_handler(request:Request,exc:sqlite3.Error):
        return JSONResponse(status_code=503,content={"detail":"Database operation failed"})
    app.include_router(health.router,prefix="/api")
    for route in [dashboard.router,datasets.router,pipeline.router,experiments.router,clusters.router,evaluation.router,districts.router,interventions.router,reports.router]:
        app.include_router(route,prefix="/api")
    return app


app=create_app()
