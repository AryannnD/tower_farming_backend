
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db.dependencies import get_sql_db
from app.core.dependencies import require_organisation_permission

from app.schemas.tower import (
    TowerCreate,
    TowerUpdate,
    TowerResponse,
    TowerDeactivateResponse,
)

from app.services.tower_service import (
    create_tower,
    get_towers,
    get_tower,
    update_tower,
    deactivate_tower,
    TowerNotFoundError,
    TowerCodeAlreadyExistsError,
    FarmNotFoundError,
    OrganizationNotFoundError,
    OrganizationInactiveError,
    TowerGroupNotFoundError,
    InvalidTowerGroupError,
)


router = APIRouter(tags=["Towers"])


# --------------------------------------------------
# FORMAT TOWER RESPONSE
# --------------------------------------------------

def format_tower_response(tower: dict) -> dict:

    return {
        "tower_id": tower["TowerID"],
        "farm_id": tower["FarmID"],
        "tower_group_id": tower["TowerGroupID"],
        "tower_name": tower["TowerName"],
        "tower_code": tower["TowerCode"],
        "tower_type": tower["TowerType"],
        "growing_system": tower["GrowingSystem"],
        "manufacturer": tower["Manufacturer"],
        "model_number": tower["ModelNumber"],
        "total_planting_sites": tower["TotalPlantingSites"],
        "active_planting_sites": tower["ActivePlantingSites"],
        "height": tower["Height"],
        "height_unit": tower["HeightUnit"],
        "installation_date": tower["InstallationDate"],
        "commissioning_date": tower["CommissioningDate"],
        "status": tower["Status"],
        "is_active": tower["IsActive"],
        "created_at": tower["CreatedAt"],
        "updated_at": tower["UpdatedAt"],
    }


# --------------------------------------------------
# CREATE TOWER
# --------------------------------------------------

@router.post(
    "/",
    response_model=TowerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_tower_endpoint(
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    tower_data: TowerCreate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Create Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        tower = create_tower(
            organisation_id=organisation_id,
            farm_id=farm_id,
            tower_data=tower_data.model_dump(),
            connection=connection,
        )

        return format_tower_response(tower)

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except TowerGroupNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except InvalidTowerGroupError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except TowerCodeAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


# --------------------------------------------------
# GET ALL TOWERS BY FARM
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[TowerResponse],
)
def get_all_towers_endpoint(
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        towers = get_towers(
            organisation_id=organisation_id,
            farm_id=farm_id,
            connection=connection,
        )

        return [
            format_tower_response(tower)
            for tower in towers
        ]

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --------------------------------------------------
# GET TOWER BY ID
# --------------------------------------------------

@router.get(
    "/{tower_id}",
    response_model=TowerResponse,
)
def get_tower_by_id_endpoint(
    tower_id: int,
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("View Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        tower = get_tower(
            tower_id=tower_id,
            organisation_id=organisation_id,
            farm_id=farm_id,
            connection=connection,
        )

        return format_tower_response(tower)

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except TowerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --------------------------------------------------
# UPDATE TOWER
# --------------------------------------------------

@router.put(
    "/{tower_id}",
    response_model=TowerResponse,
)
def update_tower_endpoint(
    tower_id: int,
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    tower_data: TowerUpdate = ...,
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        tower = update_tower(
            tower_id=tower_id,
            organisation_id=organisation_id,
            farm_id=farm_id,
            tower_data=tower_data.model_dump(),
            connection=connection,
        )

        return format_tower_response(tower)

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except TowerGroupNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except InvalidTowerGroupError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except TowerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --------------------------------------------------
# DEACTIVATE TOWER
# --------------------------------------------------

@router.delete(
    "/{tower_id}",
    response_model=TowerDeactivateResponse,
)
def deactivate_tower_endpoint(
    tower_id: int,
    farm_id: int = Query(..., gt=0),
    organisation_id: int = Query(..., gt=0),
    organisation_user: dict = Depends(
        require_organisation_permission("Manage Towers")
    ),
    connection=Depends(get_sql_db),
):

    try:
        return deactivate_tower(
            tower_id=tower_id,
            organisation_id=organisation_id,
            farm_id=farm_id,
            connection=connection,
        )

    except OrganizationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except OrganizationInactiveError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except FarmNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except TowerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
