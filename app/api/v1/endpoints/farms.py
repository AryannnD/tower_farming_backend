
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.dependencies import require_organisation_permission
from app.db.dependencies import get_sql_db

from app.schemas.farm import (
    FarmCreate,
    FarmUpdate,
    FarmResponse,
    FarmDeactivateResponse,
)

from app.services.farm_service import (
    create_farm,
    get_farms,
    get_farm,
    update_farm,
    deactivate_farm,
    FarmNotFoundError,
    FarmCodeAlreadyExistsError,
    OrganizationNotFoundError,
    OrganizationInactiveError,
)


router = APIRouter(tags=["Farms"])


# --------------------------------------------------
# CONVERT SQL SERVER RESULT TO API RESPONSE FORMAT
# --------------------------------------------------

def format_farm_response(farm: dict) -> dict:
    """Convert SQL Server column names to API field names."""

    return {
        "farm_id": farm["FarmID"],
        "organisation_id": farm["OrganisationID"],
        "farm_name": farm["FarmName"],
        "farm_code": farm["FarmCode"],
        "description": farm["Description"],
        "address": farm["Address"],
        "city": farm["City"],
        "state": farm["State"],
        "country": farm["Country"],
        "pincode": farm["Pincode"],
        "latitude": farm["Latitude"],
        "longitude": farm["Longitude"],
        "total_area": farm["TotalArea"],
        "area_unit": farm["AreaUnit"],
        "farming_type": farm["FarmingType"],
        "time_zone": farm["TimeZone"],
        "is_active": bool(farm["IsActive"]),
        "created_at": farm["CreatedAt"],
        "updated_at": farm["UpdatedAt"],
    }


# --------------------------------------------------
# 1. CREATE FARM
# --------------------------------------------------

@router.post(
    "/",
    response_model=FarmResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_farm_endpoint(
    farm_data: FarmCreate,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("Create Farms")
    ),
    connection=Depends(get_sql_db),
):
    """Create a farm inside the authorized organisation."""

    try:
        farm = create_farm(
            organisation_id=organisation_id,
            farm_data=farm_data.model_dump(),
            connection=connection,
        )

        return format_farm_response(farm)

    except OrganizationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except OrganizationInactiveError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except FarmCodeAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


# --------------------------------------------------
# 2. GET ALL FARMS FOR AN ORGANISATION
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[FarmResponse],
)
def get_farms_endpoint(
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Farms")
    ),
    connection=Depends(get_sql_db),
):
    """Retrieve active farms belonging to an organisation."""

    try:
        farms = get_farms(
            organisation_id=organisation_id,
            connection=connection,
        )

        return [
            format_farm_response(farm)
            for farm in farms
        ]

    except OrganizationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


# --------------------------------------------------
# 3. GET FARM BY ID
# --------------------------------------------------

@router.get(
    "/{farm_id}",
    response_model=FarmResponse,
)
def get_farm_endpoint(
    farm_id: int,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Farms")
    ),
    connection=Depends(get_sql_db),
):
    """Retrieve one farm belonging to the authorized organisation."""

    try:
        farm = get_farm(
            farm_id=farm_id,
            organisation_id=organisation_id,
            connection=connection,
        )

        return format_farm_response(farm)

    except FarmNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


# --------------------------------------------------
# 4. UPDATE FARM
# --------------------------------------------------

@router.put(
    "/{farm_id}",
    response_model=FarmResponse,
)
def update_farm_endpoint(
    farm_id: int,
    farm_data: FarmUpdate,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("Update Farms")
    ),
    connection=Depends(get_sql_db),
):
    """Update farm information within the authorized organisation."""

    try:
        farm = update_farm(
            farm_id=farm_id,
            organisation_id=organisation_id,
            farm_data=farm_data.model_dump(),
            connection=connection,
        )

        return format_farm_response(farm)

    except FarmNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except OrganizationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except OrganizationInactiveError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


# --------------------------------------------------
# 5. DEACTIVATE FARM
# --------------------------------------------------

@router.delete(
    "/{farm_id}",
    response_model=FarmDeactivateResponse,
)
def deactivate_farm_endpoint(
    farm_id: int,
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("Delete Farms")
    ),
    connection=Depends(get_sql_db),
):
    """Soft-delete a farm by setting IsActive to 0."""

    try:
        return deactivate_farm(
            farm_id=farm_id,
            organisation_id=organisation_id,
            connection=connection,
        )

    except FarmNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
