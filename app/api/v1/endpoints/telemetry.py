
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.dependencies import require_organisation_permission

from app.services.telemetry_service import (
    generate_and_store_simulated_readings,
    get_telemetry_readings,
    count_telemetry_readings,
)

from app.simulators.simulation_manager import (
    simulation_manager,
    DEFAULT_SIMULATION_INTERVAL,
)

from app.simulators.scenarios import get_available_scenarios


router = APIRouter(tags=["Telemetry"])


# --------------------------------------------------
# COMMON EXCEPTION HANDLER
# --------------------------------------------------

def handle_telemetry_exception(exc: Exception):
    if isinstance(exc, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    raise exc


# --------------------------------------------------
# GET AVAILABLE SIMULATION SCENARIOS
# --------------------------------------------------

@router.get("/simulate/scenarios")
def get_simulation_scenarios_endpoint(
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Sensors")
    ),
):
    return {
        "organisation_id": organisation_id,
        "scenarios": get_available_scenarios(),
    }


# --------------------------------------------------
# GENERATE ONE BATCH OF SIMULATED TELEMETRY
# --------------------------------------------------

@router.post(
    "/simulate",
    status_code=status.HTTP_201_CREATED,
)
def simulate_telemetry_endpoint(
    organisation_id: int = Query(..., gt=0),
    scenario_name: str = Query(default="normal"),
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Sensors")
    ),
):
    try:
        return generate_and_store_simulated_readings(
            organisation_id=organisation_id,
            scenario_name=scenario_name,
        )

    except ValueError as exc:
        handle_telemetry_exception(exc)


# --------------------------------------------------
# START CONTINUOUS SIMULATION
# --------------------------------------------------

@router.post("/simulate/start")
def start_simulation_endpoint(
    organisation_id: int = Query(..., gt=0),
    scenario_name: str = Query(default="normal"),
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Sensors")
    ),
):
    try:
        return simulation_manager.start_simulation(
            organisation_id=organisation_id,
            interval=DEFAULT_SIMULATION_INTERVAL,
            scenario_name=scenario_name,
        )

    except ValueError as exc:
        handle_telemetry_exception(exc)


# --------------------------------------------------
# STOP CONTINUOUS SIMULATION
# --------------------------------------------------

@router.post("/simulate/stop")
def stop_simulation_endpoint(
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Sensors")
    ),
):
    try:
        return simulation_manager.stop_simulation(
            organisation_id=organisation_id,
        )

    except ValueError as exc:
        handle_telemetry_exception(exc)


# --------------------------------------------------
# GET CONTINUOUS SIMULATION STATUS
# --------------------------------------------------

@router.get("/simulate/status")
def get_simulation_status_endpoint(
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Sensors")
    ),
):
    return simulation_manager.get_simulation_status(
        organisation_id=organisation_id,
    )


# --------------------------------------------------
# GET TELEMETRY READINGS
# --------------------------------------------------

@router.get("/")
def get_telemetry_endpoint(
    organisation_id: int = Query(..., gt=0),
    device_id: Optional[int] = Query(default=None, gt=0),
    sensor_id: Optional[int] = Query(default=None, gt=0),
    farm_id: Optional[int] = Query(default=None, gt=0),
    tower_group_id: Optional[int] = Query(default=None, gt=0),
    tower_id: Optional[int] = Query(default=None, gt=0),
    from_date: Optional[datetime] = Query(default=None),
    to_date: Optional[datetime] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    organisation_user: dict = Depends(
        require_organisation_permission("View Sensors")
    ),
):
    try:
        readings = get_telemetry_readings(
            organisation_id=organisation_id,
            device_id=device_id,
            sensor_id=sensor_id,
            farm_id=farm_id,
            tower_group_id=tower_group_id,
            tower_id=tower_id,
            from_date=from_date,
            to_date=to_date,
            limit=limit,
        )

        return {
            "organisation_id": organisation_id,
            "farm_id": farm_id,
            "tower_group_id": tower_group_id,
            "tower_id": tower_id,
            "total_returned": len(readings),
            "readings": readings,
        }

    except ValueError as exc:
        handle_telemetry_exception(exc)


# --------------------------------------------------
# COUNT TELEMETRY READINGS
# --------------------------------------------------

@router.get("/count")
def count_telemetry_endpoint(
    organisation_id: int = Query(..., gt=0),
    device_id: Optional[int] = Query(default=None, gt=0),
    sensor_id: Optional[int] = Query(default=None, gt=0),
    farm_id: Optional[int] = Query(default=None, gt=0),
    tower_group_id: Optional[int] = Query(default=None, gt=0),
    tower_id: Optional[int] = Query(default=None, gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Sensors")
    ),
):
    try:
        total = count_telemetry_readings(
            organisation_id=organisation_id,
            device_id=device_id,
            sensor_id=sensor_id,
            farm_id=farm_id,
            tower_group_id=tower_group_id,
            tower_id=tower_id,
        )

        return {
            "organisation_id": organisation_id,
            "device_id": device_id,
            "sensor_id": sensor_id,
            "farm_id": farm_id,
            "tower_group_id": tower_group_id,
            "tower_id": tower_id,
            "total_readings": total,
        }

    except ValueError as exc:
        handle_telemetry_exception(exc)
