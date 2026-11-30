
from typing import Any

from app.repositories.tower_repository import TowerRepository
from app.repositories.farm_repository import FarmRepository
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.base import BaseRepository


# --------------------------------------------------
# CUSTOM EXCEPTIONS
# --------------------------------------------------

class TowerNotFoundError(Exception):
    pass


class TowerCodeAlreadyExistsError(Exception):
    pass


class FarmNotFoundError(Exception):
    pass


class FarmInactiveError(Exception):
    pass


class OrganizationNotFoundError(Exception):
    pass


class OrganizationInactiveError(Exception):
    pass


class TowerGroupNotFoundError(Exception):
    pass


class InvalidTowerGroupError(Exception):
    pass


# --------------------------------------------------
# SHARED VALIDATION
# --------------------------------------------------

def validate_organisation_and_farm(
    organisation_id: int,
    farm_id: int,
    connection,
):
    organization_repository = OrganizationRepository(connection)
    farm_repository = FarmRepository(connection)

    organization = organization_repository.get_by_id(organisation_id)

    if not organization:
        raise OrganizationNotFoundError("Organisation not found.")

    if not organization["IsActive"]:
        raise OrganizationInactiveError("Organisation is inactive.")

    farm = farm_repository.get_by_id(
        farm_id=farm_id,
        organisation_id=organisation_id,
    )

    if not farm:
        raise FarmNotFoundError(
            "Farm not found in this organisation."
        )

    return farm


# --------------------------------------------------
# VALIDATE OPTIONAL TOWER GROUP
# --------------------------------------------------

def validate_tower_group(
    tower_group_id: int | None,
    farm_id: int,
    connection,
):
    if tower_group_id is None:
        return

    query = """
        SELECT
            TowerGroupID,
            FarmID,
            IsActive
        FROM dbo.TowerGroups
        WHERE TowerGroupID = ?
    """

    tower_group = BaseRepository(connection).fetch_one(
        query,
        (tower_group_id,),
    )

    if not tower_group:
        raise TowerGroupNotFoundError("Tower group not found.")

    if not tower_group["IsActive"]:
        raise InvalidTowerGroupError("Tower group is inactive.")

    if tower_group["FarmID"] != farm_id:
        raise InvalidTowerGroupError(
            "Tower group does not belong to the selected farm."
        )


# --------------------------------------------------
# CREATE TOWER
# --------------------------------------------------

def create_tower(
    organisation_id: int,
    farm_id: int,
    tower_data: dict[str, Any],
    connection,
) -> dict[str, Any]:

    validate_organisation_and_farm(
        organisation_id,
        farm_id,
        connection,
    )

    validate_tower_group(
        tower_data.get("tower_group_id"),
        farm_id,
        connection,
    )

    tower_repository = TowerRepository(connection)

    tower_code = tower_data["tower_code"].strip()

    if tower_repository.tower_code_exists(farm_id, tower_code):
        raise TowerCodeAlreadyExistsError(
            "This tower code is already registered in this farm."
        )

    tower_data["tower_code"] = tower_code
    tower_data["tower_name"] = tower_data["tower_name"].strip()
    tower_data["tower_type"] = tower_data["tower_type"].strip()

    return tower_repository.create_tower(
        farm_id=farm_id,
        tower_data=tower_data,
    )


# --------------------------------------------------
# GET ALL TOWERS BY FARM
# --------------------------------------------------

def get_towers(
    organisation_id: int,
    farm_id: int,
    connection,
) -> list[dict[str, Any]]:

    validate_organisation_and_farm(
        organisation_id,
        farm_id,
        connection,
    )

    tower_repository = TowerRepository(connection)

    return tower_repository.get_all_by_farm(farm_id)


# --------------------------------------------------
# GET TOWER BY ID
# --------------------------------------------------

def get_tower(
    tower_id: int,
    organisation_id: int,
    farm_id: int,
    connection,
) -> dict[str, Any]:

    validate_organisation_and_farm(
        organisation_id,
        farm_id,
        connection,
    )

    tower_repository = TowerRepository(connection)

    tower = tower_repository.get_by_id(
        tower_id=tower_id,
        farm_id=farm_id,
    )

    if not tower:
        raise TowerNotFoundError(
            "Tower not found in this farm."
        )

    return tower


# --------------------------------------------------
# UPDATE TOWER
# --------------------------------------------------

def update_tower(
    tower_id: int,
    organisation_id: int,
    farm_id: int,
    tower_data: dict[str, Any],
    connection,
) -> dict[str, Any]:

    validate_organisation_and_farm(
        organisation_id,
        farm_id,
        connection,
    )

    validate_tower_group(
        tower_data.get("tower_group_id"),
        farm_id,
        connection,
    )

    tower_repository = TowerRepository(connection)

    existing_tower = tower_repository.get_by_id(
        tower_id=tower_id,
        farm_id=farm_id,
    )

    if not existing_tower:
        raise TowerNotFoundError(
            "Tower not found in this farm."
        )

    updated_tower = tower_repository.update_tower(
        tower_id=tower_id,
        farm_id=farm_id,
        tower_data=tower_data,
    )

    if not updated_tower:
        raise TowerNotFoundError("Tower could not be updated.")

    return updated_tower


# --------------------------------------------------
# DEACTIVATE TOWER
# --------------------------------------------------

def deactivate_tower(
    tower_id: int,
    organisation_id: int,
    farm_id: int,
    connection,
) -> dict[str, Any]:

    validate_organisation_and_farm(
        organisation_id,
        farm_id,
        connection,
    )

    tower_repository = TowerRepository(connection)

    existing_tower = tower_repository.get_by_id(
        tower_id=tower_id,
        farm_id=farm_id,
    )

    if not existing_tower:
        raise TowerNotFoundError(
            "Tower not found in this farm."
        )

    success = tower_repository.deactivate_tower(
        tower_id=tower_id,
        farm_id=farm_id,
    )

    if not success:
        raise TowerNotFoundError("Tower could not be deactivated.")

    return {
        "message": "Tower deactivated successfully.",
        "tower_id": tower_id,
        "farm_id": farm_id,
    }
