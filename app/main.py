
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException

from app.api.v1.router import api_router
from app.core.config import settings

from app.db.mongodb import (
    check_mongodb_connection,
    close_mongodb_connection,
)

from app.db.sql_server import check_sql_server_connection

from app.simulators.simulation_manager import simulation_manager

from app.services.device_monitor_service import device_monitor

# MQTT integration
from app.integrations.mqtt.client import mqtt_client
from app.integrations.mqtt.subscriber import MQTTSubscriber


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage MQTT connections, background workers,
    device monitoring, and database resources.
    """

    # Application startup
    logger.info("Starting Tower Farming API...")

    # Start device offline monitoring.
    try:
        device_monitor.start()
        logger.info("Device offline monitoring started.")
    except Exception:
        logger.exception("Device monitor startup failed.")

    # Initialize MQTT subscriber before starting the client.
    app.state.mqtt_subscriber = None

    if settings.MQTT_ENABLED:
        try:
            app.state.mqtt_subscriber = MQTTSubscriber(
                mqtt_client.client
            )

            mqtt_started = mqtt_client.start()

            if mqtt_started:
                logger.info("MQTT client startup initiated.")
            else:
                logger.warning("MQTT client could not be started.")

        except Exception:
            logger.exception("MQTT initialization failed.")

    else:
        logger.info("MQTT integration is disabled.")

    yield

    # Application shutdown
    logger.info("Shutting down Tower Farming API...")

    # Stop continuous sensor simulation workers.
    simulation_manager.stop_all()

    # Stop device monitoring.
    device_monitor.stop()

    # Disconnect MQTT before closing application resources.
    mqtt_client.stop()

    # Close MongoDB connection.
    close_mongodb_connection()

    logger.info("Tower Farming API shutdown complete.")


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
