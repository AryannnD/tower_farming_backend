


from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from app.api.v1.router import api_router
from app.core.config import settings
from app.db.mongodb import (
    check_mongodb_connection,
    close_mongodb_connection,
)
from app.db.sql_server import check_sql_server_connection


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage database resources during application startup and shutdown."""
    yield
    close_mongodb_connection()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# Register API v1 routes
app.include_router(
    api_router,
    prefix=settings.API_V1_PREFIX,
)


@app.get("/", tags=["Root"])
def root():
    return {
        "message": "Welcome to Tower Farming API",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


@app.get("/health/databases", tags=["Health"])
def database_health_check():

    # Check MongoDB
    try:
        check_mongodb_connection()
        mongodb_status = "connected"
    except Exception:
        mongodb_status = "disconnected"

    # Check Azure SQL Server
    try:
        check_sql_server_connection()
        sql_server_status = "connected"
    except Exception:
        sql_server_status = "disconnected"

    # Determine overall status
    overall_status = (
        "healthy"
        if mongodb_status == "connected"
        and sql_server_status == "connected"
        else "degraded"
    )

    return {
        "status": overall_status,
        "databases": {
            "mongodb": mongodb_status,
            "sql_server": sql_server_status,
        },
    }
