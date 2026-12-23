
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db.dependencies import get_sql_db
from app.core.dependencies import require_organisation_permission

from app.schemas.device import (
    DeviceCreate,
    DeviceUpdate,
    DeviceStatusUpdate,
    DeviceResponse,
    DeviceStatus,
)

from app.services.device_service import (
    create_device,
    get_devices,
    get_device,
    update_device,
    update_device_status,
    deactivate_device,
    DeviceNotFoundError,
    DeviceCodeAlreadyExistsError,
    MQTTClientIDAlreadyExistsError,
    OrganizationNotFoundError,
    OrganizationInactiveError,
    InvalidDeviceAssignmentError,
)


router = APIRouter(tags=["Devices"])


# --------------------------------------------------
# FORMAT DEVICE RESPONSE
# --------------------------------------------------

def format_device_response(device: dict) -> dict:

    return {
        "device_id": device["DeviceID"],
        "organisation_id": device["OrganisationID"],
        "device_name": device["DeviceName"],
        "device_code": device["DeviceCode"],
        "device_type": device["DeviceType"],
        "tower_group_id": device["TowerGroupID"],
        "tower_id": device["TowerID"],
        "manufacturer": device["Manufacturer"],
        "model_number": device["ModelNumber"],
        "serial_number": device["SerialNumber"],
        "firmware_version": device["FirmwareVersion"],
        "hardware_version": device["HardwareVersion"],
        "mac_address": device["MACAddress"],
        "ip_address": device["IPAddress"],
        "communication_protocol": device["CommunicationProtocol"],
        "mqtt_client_id": device["MQTTClientID"],
        "installation_date": device["InstallationDate"],
        "status": device["Status"],
        "last_seen_at": device["LastSeenAt"],
        "is_active": device["IsActive"],
        "created_at": device["CreatedAt"],
        "updated_at": device["UpdatedAt"],
    }


# --------------------------------------------------
# COMMON EXCEPTION HANDLER
# --------------------------------------------------

def handle_device_exception(exc: Exception):

    if isinstance(exc, OrganizationNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    if isinstance(exc, OrganizationInactiveError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    if isinstance(exc, DeviceNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    if isinstance(exc, DeviceCodeAlreadyExistsError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    if isinstance(exc, MQTTClientIDAlreadyExistsError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    if isinstance(exc, InvalidDeviceAssignmentError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    raise exc


# --------------------------------------------------
# REGISTER DEVICE
# --------------------------------------------------

@router.post(
    "/",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_device_endpoint(
    organisation_id: int = Query(..., gt=0),
    device_data: DeviceCreate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Register Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        device = create_device(
            organisation_id=organisation_id,
            device_data=device_data.model_dump(by_alias=True),
            connection=connection,
        )

        return format_device_response(device)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        DeviceCodeAlreadyExistsError,
        MQTTClientIDAlreadyExistsError,
        InvalidDeviceAssignmentError,
    ) as exc:
        handle_device_exception(exc)


# --------------------------------------------------
# GET ALL DEVICES
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[DeviceResponse],
)
def get_all_devices_endpoint(
    organisation_id: int = Query(..., gt=0),
    tower_id: Optional[int] = Query(default=None, gt=0),
    tower_group_id: Optional[int] = Query(default=None, gt=0),
    device_status: Optional[DeviceStatus] = Query(default=None, alias="status"),
    organisation_user: dict = Depends(
        require_organisation_permission("View Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        devices = get_devices(
            organisation_id=organisation_id,
            tower_id=tower_id,
            tower_group_id=tower_group_id,
            status=device_status,
            connection=connection,
        )

        return [
            format_device_response(device)
            for device in devices
        ]

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        InvalidDeviceAssignmentError,
    ) as exc:
        handle_device_exception(exc)


# --------------------------------------------------
# GET DEVICE BY ID
# --------------------------------------------------

@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
)
def get_device_by_id_endpoint(
    device_id: int,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        device = get_device(
            device_id=device_id,
            organisation_id=organisation_id,
            connection=connection,
        )

        return format_device_response(device)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        DeviceNotFoundError,
    ) as exc:
        handle_device_exception(exc)


# --------------------------------------------------
# UPDATE DEVICE
# --------------------------------------------------

@router.put(
    "/{device_id}",
    response_model=DeviceResponse,
)
def update_device_endpoint(
    device_id: int,
    organisation_id: int = Query(..., gt=0),
    device_data: DeviceUpdate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        device = update_device(
            device_id=device_id,
            organisation_id=organisation_id,
            device_data=device_data.model_dump(
                exclude_unset=True,
                by_alias=True,
            ),
            connection=connection,
        )

        return format_device_response(device)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        DeviceNotFoundError,
        DeviceCodeAlreadyExistsError,
        MQTTClientIDAlreadyExistsError,
        InvalidDeviceAssignmentError,
    ) as exc:
        handle_device_exception(exc)


# --------------------------------------------------
# UPDATE DEVICE STATUS
# --------------------------------------------------

@router.patch(
    "/{device_id}/status",
    response_model=DeviceResponse,
)
def update_device_status_endpoint(
    device_id: int,
    organisation_id: int = Query(..., gt=0),
    status_data: DeviceStatusUpdate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        device = update_device_status(
            device_id=device_id,
            organisation_id=organisation_id,
            status=status_data.status,
            connection=connection,
        )

        return format_device_response(device)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        DeviceNotFoundError,
    ) as exc:
        handle_device_exception(exc)


# --------------------------------------------------
# DEACTIVATE DEVICE
# --------------------------------------------------

@router.delete(
    "/{device_id}",
)
def deactivate_device_endpoint(
    device_id: int,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        return deactivate_device(
            device_id=device_id,
            organisation_id=organisation_id,
            connection=connection,
        )

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        DeviceNotFoundError,
    ) as exc:
        handle_device_exception(exc)
