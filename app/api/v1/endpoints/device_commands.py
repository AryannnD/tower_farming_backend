
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)

from app.db.dependencies import get_sql_db
from app.core.dependencies import require_organisation_permission

from app.schemas.device_command import (
    DeviceCommandCreate,
    DeviceCommandResponse,
    DeviceCommandListResponse,
    CommandStatus,
)

from app.services.device_command_service import (
    create_device_command,
    get_device_command,
    get_device_commands,
    CommandDeviceNotFoundError,
    DeviceOfflineError,
    CommandCodeAlreadyExistsError,
    DeviceCommandNotFoundError,
)

from app.services.device_service import (
    OrganizationNotFoundError,
    OrganizationInactiveError,
)


router = APIRouter(tags=["Device Commands"])


# --------------------------------------------------
# FORMAT DEVICE COMMAND RESPONSE
# --------------------------------------------------

def format_command_response(command: dict) -> dict:
    """
    Convert SQL Server command record into API response format.
    """

    return DeviceCommandResponse.model_validate(
        command
    ).model_dump()


# --------------------------------------------------
# COMMON EXCEPTION HANDLER
# --------------------------------------------------

def handle_command_exception(exc: Exception):

    if isinstance(
        exc,
        (OrganizationNotFoundError, CommandDeviceNotFoundError,
         DeviceCommandNotFoundError),
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    if isinstance(exc, OrganizationInactiveError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    if isinstance(
        exc,
        (DeviceOfflineError, CommandCodeAlreadyExistsError),
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    if isinstance(exc, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    raise exc


# --------------------------------------------------
# CREATE AND PUBLISH DEVICE COMMAND
# --------------------------------------------------

@router.post(
    "/",
)
def create_device_command_endpoint(
    response: Response,
    device_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    command_data: DeviceCommandCreate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        result = create_device_command(
            organisation_id=organisation_id,
            device_id=device_id,
            command_data=command_data.model_dump(
                by_alias=True,
            ),
            connection=connection,
        )

        command = result["command"]

        response.status_code = (
            status.HTTP_200_OK
            if result.get("duplicate")
            else (
                status.HTTP_201_CREATED
                if result.get("published")
                else status.HTTP_202_ACCEPTED
            )
        )

        return {
            "message": result["message"],
            "duplicate": result.get("duplicate", False),
            "published": result.get("published", False),
            "command": format_command_response(command),
        }

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        CommandDeviceNotFoundError,
        DeviceOfflineError,
        CommandCodeAlreadyExistsError,
        ValueError,
    ) as exc:
        handle_command_exception(exc)


# --------------------------------------------------
# GET ALL DEVICE COMMANDS
# --------------------------------------------------

@router.get(
    "/",
    response_model=DeviceCommandListResponse,
)
def get_all_device_commands_endpoint(
    organisation_id: int = Query(..., gt=0),
    device_id: Optional[int] = Query(default=None, gt=0),
    command_status: Optional[CommandStatus] = Query(
        default=None,
        alias="status",
    ),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        commands = get_device_commands(
            organisation_id=organisation_id,
            device_id=device_id,
            status=command_status,
            limit=limit,
            offset=offset,
            connection=connection,
        )

        formatted_commands = [
            format_command_response(command)
            for command in commands
        ]

        return {
            "total_returned": len(formatted_commands),
            "limit": limit,
            "offset": offset,
            "commands": formatted_commands,
        }

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        ValueError,
    ) as exc:
        handle_command_exception(exc)


# --------------------------------------------------
# GET DEVICE COMMAND BY ID
# --------------------------------------------------

@router.get(
    "/{command_id}",
    response_model=DeviceCommandResponse,
)
def get_device_command_by_id_endpoint(
    command_id: int,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Devices")
    ),
    connection=Depends(get_sql_db),
):

    try:
        command = get_device_command(
            command_id=command_id,
            organisation_id=organisation_id,
            connection=connection,
        )

        return format_command_response(command)

    except (
        OrganizationNotFoundError,
        OrganizationInactiveError,
        DeviceCommandNotFoundError,
    ) as exc:
        handle_command_exception(exc)
