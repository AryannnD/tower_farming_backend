
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db.dependencies import get_sql_db
from app.core.dependencies import require_organisation_permission

from app.schemas.sensor import (
    SensorCreate,
    SensorUpdate,
    SensorStatusUpdate,
    SensorResponse,
    SensorStatus,
)

from app.services.sensor_service import (
    create_sensor,
    get_sensors,
    get_sensor,
    update_sensor,
    update_sensor_status,
    deactivate_sensor,
    SensorNotFoundError,
    SensorCodeAlreadyExistsError,
    OrganizationNotFoundError,
    OrganizationInactiveError,
    DeviceNotFoundError,
    DeviceInactiveError,
    InvalidSensorLocationError,
    NutrientTankNotFoundError,
    InvalidSensorConfigurationError,
)


router = APIRouter(tags=["Sensors"])


# --------------------------------------------------
# FORMAT SENSOR RESPONSE
# --------------------------------------------------

def format_sensor_response(sensor: dict) -> dict:

    return {
        "sensor_id": sensor["SensorID"],
        "organisation_id": sensor["OrganisationID"],
        "device_id": sensor["DeviceID"],
        "farm_id": sensor["FarmID"],
        "tower_group_id": sensor["TowerGroupID"],
        "tower_id": sensor["TowerID"],
        "nutrient_tank_id": sensor["NutrientTankID"],
        "sensor_name": sensor["SensorName"],
        "sensor_code": sensor["SensorCode"],
        "sensor_type": sensor["SensorType"],
        "measurement_parameter": sensor["MeasurementParameter"],
        "measurement_unit": sensor["MeasurementUnit"],
        "manufacturer": sensor["Manufacturer"],
        "model_number": sensor["ModelNumber"],
        "serial_number": sensor["SerialNumber"],
        "communication_interface": sensor["CommunicationInterface"],
        "modbus_address": sensor["ModbusAddress"],
        "register_configuration": (
            sensor["RegisterConfiguration"]
            if isinstance(sensor["RegisterConfiguration"], dict)
            else (
                __import__("json").loads(sensor["RegisterConfiguration"])
                if sensor["RegisterConfiguration"]
                else None
            )
        ),
        "calibration_date": sensor["CalibrationDate"],
        "next_calibration_date": sensor["NextCalibrationDate"],
        "installation_date": sensor["InstallationDate"],
        "status": sensor["Status"],
        "is_active": sensor["IsActive"],
        "created_at": sensor["CreatedAt"],
        "updated_at": sensor["UpdatedAt"],
    }


# --------------------------------------------------
# COMMON EXCEPTION HANDLER
# --------------------------------------------------

def handle_sensor_exception(exc: Exception):

    if isinstance(exc, (OrganizationNotFoundError, DeviceNotFoundError, SensorNotFoundError, NutrientTankNotFoundError)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    if isinstance(exc, OrganizationInactiveError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    if isinstance(exc, (DeviceInactiveError, InvalidSensorLocationError, InvalidSensorConfigurationError)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    if isinstance(exc, SensorCodeAlreadyExistsError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    raise exc


# --------------------------------------------------
# REGISTER SENSOR
# --------------------------------------------------

@router.post(
    "/",
    response_model=SensorResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_sensor_endpoint(
    organisation_id: int = Query(..., gt=0),
    sensor_data: SensorCreate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Sensors")
    ),
    connection=Depends(get_sql_db),
):

    try:
        sensor = create_sensor(
            organisation_id=organisation_id,
            sensor_data=sensor_data.model_dump(by_alias=True),
            connection=connection,
        )

        return format_sensor_response(sensor)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        DeviceNotFoundError,
        DeviceInactiveError,
        InvalidSensorLocationError,
        NutrientTankNotFoundError,
        SensorCodeAlreadyExistsError,
        InvalidSensorConfigurationError,
        ValueError,
    ) as exc:
        handle_sensor_exception(exc)


# --------------------------------------------------
# GET ALL SENSORS
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[SensorResponse],
)
def get_all_sensors_endpoint(
    organisation_id: int = Query(..., gt=0),
    device_id: Optional[int] = Query(default=None, gt=0),
    farm_id: Optional[int] = Query(default=None, gt=0),
    tower_group_id: Optional[int] = Query(default=None, gt=0),
    tower_id: Optional[int] = Query(default=None, gt=0),
    sensor_status: Optional[SensorStatus] = Query(default=None, alias="status"),
    organisation_user: dict = Depends(
        require_organisation_permission("View Sensors")
    ),
    connection=Depends(get_sql_db),
):

    try:
        sensors = get_sensors(
            organisation_id=organisation_id,
            connection=connection,
            device_id=device_id,
            farm_id=farm_id,
            tower_group_id=tower_group_id,
            tower_id=tower_id,
            status=sensor_status,
        )

        return [
            format_sensor_response(sensor)
            for sensor in sensors
        ]

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
    ) as exc:
        handle_sensor_exception(exc)


# --------------------------------------------------
# GET SENSOR BY ID
# --------------------------------------------------

@router.get(
    "/{sensor_id}",
    response_model=SensorResponse,
)
def get_sensor_by_id_endpoint(
    sensor_id: int,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Sensors")
    ),
    connection=Depends(get_sql_db),
):

    try:
        sensor = get_sensor(
            sensor_id=sensor_id,
            organisation_id=organisation_id,
            connection=connection,
        )

        return format_sensor_response(sensor)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        SensorNotFoundError,
    ) as exc:
        handle_sensor_exception(exc)


# --------------------------------------------------
# UPDATE SENSOR
# --------------------------------------------------

@router.put(
    "/{sensor_id}",
    response_model=SensorResponse,
)
def update_sensor_endpoint(
    sensor_id: int,
    organisation_id: int = Query(..., gt=0),
    sensor_data: SensorUpdate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Sensors")
    ),
    connection=Depends(get_sql_db),
):

    try:
        sensor = update_sensor(
            sensor_id=sensor_id,
            organisation_id=organisation_id,
            sensor_data=sensor_data.model_dump(
                exclude_unset=True,
                by_alias=True,
            ),
            connection=connection,
        )

        return format_sensor_response(sensor)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        SensorNotFoundError,
        SensorCodeAlreadyExistsError,
        DeviceNotFoundError,
        DeviceInactiveError,
        InvalidSensorLocationError,
        NutrientTankNotFoundError,
        InvalidSensorConfigurationError,
        ValueError,
    ) as exc:
        handle_sensor_exception(exc)


# --------------------------------------------------
# UPDATE SENSOR STATUS
# --------------------------------------------------

@router.patch(
    "/{sensor_id}/status",
    response_model=SensorResponse,
)
def update_sensor_status_endpoint(
    sensor_id: int,
    organisation_id: int = Query(..., gt=0),
    status_data: SensorStatusUpdate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Sensors")
    ),
    connection=Depends(get_sql_db),
):

    try:
        sensor = update_sensor_status(
            sensor_id=sensor_id,
            organisation_id=organisation_id,
            status=status_data.status,
            connection=connection,
        )

        return format_sensor_response(sensor)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        SensorNotFoundError,
    ) as exc:
        handle_sensor_exception(exc)


# --------------------------------------------------
# DEACTIVATE SENSOR
# --------------------------------------------------

@router.delete(
    "/{sensor_id}",
)
def deactivate_sensor_endpoint(
    sensor_id: int,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Sensors")
    ),
    connection=Depends(get_sql_db),
):

    try:
        return deactivate_sensor(
            sensor_id=sensor_id,
            organisation_id=organisation_id,
            connection=connection,
        )

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        SensorNotFoundError,
    ) as exc:
        handle_sensor_exception(exc)
