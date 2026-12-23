
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db.dependencies import get_sql_db
from app.core.dependencies import require_organisation_permission

from app.schemas.actuator import (
    ActuatorCreate,
    ActuatorUpdate,
    ActuatorStatusUpdate,
    ActuatorResponse,
    ActuatorStatus,
)

from app.services.actuator_service import (
    create_actuator,
    get_actuators,
    get_actuator,
    update_actuator,
    update_actuator_status,
    deactivate_actuator,
    ActuatorNotFoundError,
    ActuatorCodeAlreadyExistsError,
    OrganizationNotFoundError,
    OrganizationInactiveError,
    DeviceNotFoundError,
    DeviceInactiveError,
    InvalidActuatorLocationError,
)


router = APIRouter(tags=["Actuators"])


# --------------------------------------------------
# FORMAT ACTUATOR RESPONSE
# --------------------------------------------------

def format_actuator_response(actuator: dict) -> dict:

    return {
        "actuator_id": actuator["ActuatorID"],
        "organisation_id": actuator["OrganisationID"],
        "device_id": actuator["DeviceID"],
        "farm_id": actuator["FarmID"],
        "tower_group_id": actuator["TowerGroupID"],
        "tower_id": actuator["TowerID"],
        "actuator_name": actuator["ActuatorName"],
        "actuator_code": actuator["ActuatorCode"],
        "actuator_type": actuator["ActuatorType"],
        "manufacturer": actuator["Manufacturer"],
        "model_number": actuator["ModelNumber"],
        "serial_number": actuator["SerialNumber"],
        "control_interface": actuator["ControlInterface"],
        "communication_protocol": actuator["CommunicationProtocol"],
        "rated_voltage": actuator["RatedVoltage"],
        "rated_power": actuator["RatedPower"],
        "power_unit": actuator["PowerUnit"],
        "minimum_operating_value": actuator["MinimumOperatingValue"],
        "maximum_operating_value": actuator["MaximumOperatingValue"],
        "status": actuator["Status"],
        "last_activated_at": actuator["LastActivatedAt"],
        "installation_date": actuator["InstallationDate"],
        "is_active": actuator["IsActive"],
        "created_at": actuator["CreatedAt"],
        "updated_at": actuator["UpdatedAt"],
    }


# --------------------------------------------------
# COMMON EXCEPTION HANDLER
# --------------------------------------------------

def handle_actuator_exception(exc: Exception):

    if isinstance(
        exc,
        (
            OrganizationNotFoundError,
            DeviceNotFoundError,
            ActuatorNotFoundError,
        ),
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    if isinstance(
        exc,
        (
            OrganizationInactiveError,
            DeviceInactiveError,
            InvalidActuatorLocationError,
            ValueError,
        ),
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    if isinstance(exc, ActuatorCodeAlreadyExistsError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    raise exc


# --------------------------------------------------
# REGISTER ACTUATOR
# --------------------------------------------------

@router.post(
    "/",
    response_model=ActuatorResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_actuator_endpoint(
    organisation_id: int = Query(..., gt=0),
    actuator_data: ActuatorCreate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        actuator = create_actuator(
            organisation_id=organisation_id,
            actuator_data=actuator_data.model_dump(by_alias=True),
            connection=connection,
        )

        return format_actuator_response(actuator)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        DeviceNotFoundError,
        DeviceInactiveError,
        InvalidActuatorLocationError,
        ActuatorCodeAlreadyExistsError,
        ValueError,
    ) as exc:
        handle_actuator_exception(exc)


# --------------------------------------------------
# GET ALL ACTUATORS
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[ActuatorResponse],
)
def get_all_actuators_endpoint(
    organisation_id: int = Query(..., gt=0),
    device_id: Optional[int] = Query(default=None, gt=0),
    farm_id: Optional[int] = Query(default=None, gt=0),
    tower_group_id: Optional[int] = Query(default=None, gt=0),
    tower_id: Optional[int] = Query(default=None, gt=0),
    actuator_type: Optional[str] = Query(default=None),
    actuator_status: Optional[ActuatorStatus] = Query(
        default=None,
        alias="status",
    ),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        actuators = get_actuators(
            organisation_id=organisation_id,
            connection=connection,
            device_id=device_id,
            farm_id=farm_id,
            tower_group_id=tower_group_id,
            tower_id=tower_id,
            actuator_type=actuator_type,
            status=actuator_status,
            limit=limit,
            offset=offset,
        )

        return [
            format_actuator_response(actuator)
            for actuator in actuators
        ]

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
    ) as exc:
        handle_actuator_exception(exc)


# --------------------------------------------------
# GET ACTUATOR BY ID
# --------------------------------------------------

@router.get(
    "/{actuator_id}",
    response_model=ActuatorResponse,
)
def get_actuator_by_id_endpoint(
    actuator_id: int,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        actuator = get_actuator(
            actuator_id=actuator_id,
            organisation_id=organisation_id,
            connection=connection,
        )

        return format_actuator_response(actuator)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        ActuatorNotFoundError,
    ) as exc:
        handle_actuator_exception(exc)


# --------------------------------------------------
# UPDATE ACTUATOR
# --------------------------------------------------

@router.put(
    "/{actuator_id}",
    response_model=ActuatorResponse,
)
def update_actuator_endpoint(
    actuator_id: int,
    organisation_id: int = Query(..., gt=0),
    actuator_data: ActuatorUpdate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        actuator = update_actuator(
            actuator_id=actuator_id,
            organisation_id=organisation_id,
            actuator_data=actuator_data.model_dump(
                exclude_unset=True,
                by_alias=True,
            ),
            connection=connection,
        )

        return format_actuator_response(actuator)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        ActuatorNotFoundError,
        ActuatorCodeAlreadyExistsError,
        DeviceNotFoundError,
        DeviceInactiveError,
        InvalidActuatorLocationError,
        ValueError,
    ) as exc:
        handle_actuator_exception(exc)


# --------------------------------------------------
# UPDATE ACTUATOR STATUS
# --------------------------------------------------

@router.patch(
    "/{actuator_id}/status",
    response_model=ActuatorResponse,
)
def update_actuator_status_endpoint(
    actuator_id: int,
    organisation_id: int = Query(..., gt=0),
    status_data: ActuatorStatusUpdate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        actuator = update_actuator_status(
            actuator_id=actuator_id,
            organisation_id=organisation_id,
            status=status_data.status,
            connection=connection,
        )

        return format_actuator_response(actuator)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        ActuatorNotFoundError,
    ) as exc:
        handle_actuator_exception(exc)


# --------------------------------------------------
# DEACTIVATE ACTUATOR
# --------------------------------------------------

@router.delete(
    "/{actuator_id}",
)
def deactivate_actuator_endpoint(
    actuator_id: int,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        return deactivate_actuator(
            actuator_id=actuator_id,
            organisation_id=organisation_id,
            connection=connection,
        )

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        ActuatorNotFoundError,
    ) as exc:
        handle_actuator_exception(exc)
