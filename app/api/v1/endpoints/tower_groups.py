
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db.dependencies import get_sql_db
from app.core.dependencies import require_organisation_permission

from app.schemas.tower_group import (
    TowerGroupCreate,
    TowerGroupUpdate,
    TowerGroupResponse,
    TowerGroupDeactivateResponse,
)

from app.services.tower_group_service import (
    create_tower_group,
    get_tower_groups,
    get_tower_group,
    update_tower_group,
    deactivate_tower_group,
    TowerGroupNotFoundError,
    TowerGroupCodeAlreadyExistsError,
    FarmNotFoundError,
    OrganizationNotFoundError,
    OrganizationInactiveError,
)


router = APIRouter(tags=["Tower Groups"])


# --------------------------------------------------
# FORMAT TOWER GROUP RESPONSE
# --------------------------------------------------

def format_tower_group_response(group: dict) -> dict:

    return {
        "tower_group_id": group["TowerGroupID"],
        "farm_id": group["FarmID"],
        "group_name": group["GroupName"],
        "group_code": group["GroupCode"],
        "description": group["Description"],
        "crop_name": group["CropName"],
        "crop_variety": group["CropVariety"],
        "nutrient_tank_name": group["NutrientTankName"],
        "nutrient_tank_capacity": group["NutrientTankCapacity"],
        "nutrient_tank_capacity_unit": group["NutrientTankCapacityUnit"],
        "status": group["Status"],
        "is_active": group["IsActive"],
        "created_at": group["CreatedAt"],
        "updated_at": group["UpdatedAt"],
    }


# --------------------------------------------------
# CREATE TOWER GROUP
# --------------------------------------------------

@router.post(
    "/",
    response_model=TowerGroupResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_tower_group_endpoint(
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    group_data: TowerGroupCreate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Create Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        group = create_tower_group(
            farm_id=farm_id,
            organisation_id=organisation_id,
            group_data=group_data.model_dump(),
            connection=connection,
        )

        return format_tower_group_response(group)

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except TowerGroupCodeAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


# --------------------------------------------------
# GET ALL TOWER GROUPS BY FARM
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[TowerGroupResponse],
)
def get_all_tower_groups_endpoint(
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        groups = get_tower_groups(
            farm_id=farm_id,
            organisation_id=organisation_id,
            connection=connection,
        )

        return [
            format_tower_group_response(group)
            for group in groups
        ]

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --------------------------------------------------
# GET TOWER GROUP BY ID
# --------------------------------------------------

@router.get(
    "/{tower_group_id}",
    response_model=TowerGroupResponse,
)
def get_tower_group_by_id_endpoint(
    tower_group_id: int,
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        group = get_tower_group(
            tower_group_id=tower_group_id,
            farm_id=farm_id,
            organisation_id=organisation_id,
            connection=connection,
        )

        return format_tower_group_response(group)

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except TowerGroupNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --------------------------------------------------
# UPDATE TOWER GROUP
# --------------------------------------------------

@router.put(
    "/{tower_group_id}",
    response_model=TowerGroupResponse,
)
def update_tower_group_endpoint(
    tower_group_id: int,
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    group_data: TowerGroupUpdate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        group = update_tower_group(
            tower_group_id=tower_group_id,
            farm_id=farm_id,
            organisation_id=organisation_id,
            group_data=group_data.model_dump(),
            connection=connection,
        )

        return format_tower_group_response(group)

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except TowerGroupNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --------------------------------------------------
# DEACTIVATE TOWER GROUP
# --------------------------------------------------

@router.delete(
    "/{tower_group_id}",
    response_model=TowerGroupDeactivateResponse,
)
def deactivate_tower_group_endpoint(
    tower_group_id: int,
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        return deactivate_tower_group(
            tower_group_id=tower_group_id,
            farm_id=farm_id,
            organisation_id=organisation_id,
            connection=connection,
        )

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except TowerGroupNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
