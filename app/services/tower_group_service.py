
from typing import Any

from app.repositories.tower_group_repository import TowerGroupRepository
from app.repositories.farm_repository import FarmRepository
from app.repositories.organization_repository import OrganizationRepository


# --------------------------------------------------
# CUSTOM EXCEPTIONS
# --------------------------------------------------

class TowerGroupNotFoundError(Exception):
    pass


class TowerGroupCodeAlreadyExistsError(Exception):
    pass


class FarmNotFoundError(Exception):
    pass


class OrganizationNotFoundError(Exception):
    pass


class OrganizationInactiveError(Exception):
    pass


# --------------------------------------------------
# VALIDATE ORGANISATION AND FARM
# --------------------------------------------------

def validate_farm_and_organisation(
    farm_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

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
# CREATE TOWER GROUP
# --------------------------------------------------

def create_tower_group(
    farm_id: int,
    organisation_id: int,
    group_data: dict[str, Any],
    connection,
) -> dict[str, Any]:

    validate_farm_and_organisation(
        farm_id=farm_id,
        organisation_id=organisation_id,
        connection=connection,
    )

    tower_group_repository = TowerGroupRepository(connection)

    group_code = group_data["group_code"].strip()
    group_name = group_data["group_name"].strip()

    if tower_group_repository.group_code_exists(farm_id, group_code):
        raise TowerGroupCodeAlreadyExistsError(
            "This tower group code is already registered in this farm."
        )

    group_data["group_code"] = group_code
    group_data["group_name"] = group_name

    return tower_group_repository.create_tower_group(
        farm_id=farm_id,
        group_data=group_data,
    )


# --------------------------------------------------
# GET ALL TOWER GROUPS
# --------------------------------------------------

def get_tower_groups(
    farm_id: int,
    organisation_id: int,
    connection,
) -> list[dict[str, Any]]:

    validate_farm_and_organisation(
        farm_id=farm_id,
        organisation_id=organisation_id,
        connection=connection,
    )

    tower_group_repository = TowerGroupRepository(connection)

    return tower_group_repository.get_all_by_farm(farm_id)


# --------------------------------------------------
# GET TOWER GROUP BY ID
# --------------------------------------------------

def get_tower_group(
    tower_group_id: int,
    farm_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    validate_farm_and_organisation(
        farm_id=farm_id,
        organisation_id=organisation_id,
        connection=connection,
    )

    tower_group_repository = TowerGroupRepository(connection)

    tower_group = tower_group_repository.get_by_id(
        tower_group_id=tower_group_id,
        farm_id=farm_id,
    )

    if not tower_group:
        raise TowerGroupNotFoundError(
            "Tower group not found in this farm."
        )

    return tower_group


# --------------------------------------------------
# UPDATE TOWER GROUP
# --------------------------------------------------

def update_tower_group(
    tower_group_id: int,
    farm_id: int,
    organisation_id: int,
    group_data: dict[str, Any],
    connection,
) -> dict[str, Any]:

    validate_farm_and_organisation(
        farm_id=farm_id,
        organisation_id=organisation_id,
        connection=connection,
    )

    tower_group_repository = TowerGroupRepository(connection)

    existing_group = tower_group_repository.get_by_id(
        tower_group_id=tower_group_id,
        farm_id=farm_id,
    )

    if not existing_group:
        raise TowerGroupNotFoundError(
            "Tower group not found in this farm."
        )

    group_data["group_name"] = group_data["group_name"].strip()

    updated_group = tower_group_repository.update_tower_group(
        tower_group_id=tower_group_id,
        farm_id=farm_id,
        group_data=group_data,
    )

    if not updated_group:
        raise TowerGroupNotFoundError(
            "Tower group could not be updated."
        )

    return updated_group


# --------------------------------------------------
# DEACTIVATE TOWER GROUP
# --------------------------------------------------

def deactivate_tower_group(
    tower_group_id: int,
    farm_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    validate_farm_and_organisation(
        farm_id=farm_id,
        organisation_id=organisation_id,
        connection=connection,
    )

    tower_group_repository = TowerGroupRepository(connection)

    existing_group = tower_group_repository.get_by_id(
        tower_group_id=tower_group_id,
        farm_id=farm_id,
    )

    if not existing_group:
        raise TowerGroupNotFoundError(
            "Tower group not found in this farm."
        )

    success = tower_group_repository.deactivate_tower_group(
        tower_group_id=tower_group_id,
        farm_id=farm_id,
    )

    if not success:
        raise TowerGroupNotFoundError(
            "Tower group could not be deactivated."
        )

    return {
        "message": "Tower group deactivated successfully.",
        "tower_group_id": tower_group_id,
        "farm_id": farm_id,
    }
