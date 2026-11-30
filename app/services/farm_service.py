
from typing import Any

from app.repositories.farm_repository import FarmRepository
from app.repositories.organization_repository import OrganizationRepository


# --------------------------------------------------
# CUSTOM EXCEPTIONS
# --------------------------------------------------

class FarmNotFoundError(Exception):
    pass


class FarmCodeAlreadyExistsError(Exception):
    pass


class OrganizationNotFoundError(Exception):
    pass


class OrganizationInactiveError(Exception):
    pass


# --------------------------------------------------
# CREATE FARM
# --------------------------------------------------

def create_farm(
    organisation_id: int,
    farm_data: dict[str, Any],
    connection,
) -> dict[str, Any]:

    organization_repository = OrganizationRepository(connection)
    farm_repository = FarmRepository(connection)

    organization = organization_repository.get_by_id(organisation_id)

    if not organization:
        raise OrganizationNotFoundError("Organisation not found.")

    if not organization["IsActive"]:
        raise OrganizationInactiveError("Organisation is inactive.")

    farm_code = farm_data["farm_code"].strip()

    if farm_repository.farm_code_exists(organisation_id, farm_code):
        raise FarmCodeAlreadyExistsError(
            "This farm code is already registered in this organisation."
        )

    farm_data["farm_code"] = farm_code
    farm_data["farm_name"] = farm_data["farm_name"].strip()

    return farm_repository.create_farm(
        organisation_id=organisation_id,
        farm_data=farm_data,
    )


# --------------------------------------------------
# GET ALL FARMS
# --------------------------------------------------

def get_farms(
    organisation_id: int,
    connection,
) -> list[dict[str, Any]]:

    organization_repository = OrganizationRepository(connection)
    organization = organization_repository.get_by_id(organisation_id)

    if not organization:
        raise OrganizationNotFoundError("Organisation not found.")

    farm_repository = FarmRepository(connection)

    return farm_repository.get_all_by_organisation(organisation_id)


# --------------------------------------------------
# GET FARM BY ID
# --------------------------------------------------

def get_farm(
    farm_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    farm_repository = FarmRepository(connection)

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
# UPDATE FARM
# --------------------------------------------------

def update_farm(
    farm_id: int,
    organisation_id: int,
    farm_data: dict[str, Any],
    connection,
) -> dict[str, Any]:

    organization_repository = OrganizationRepository(connection)
    organization = organization_repository.get_by_id(organisation_id)

    if not organization:
        raise OrganizationNotFoundError("Organisation not found.")

    if not organization["IsActive"]:
        raise OrganizationInactiveError("Organisation is inactive.")

    farm_repository = FarmRepository(connection)

    existing_farm = farm_repository.get_by_id(
        farm_id=farm_id,
        organisation_id=organisation_id,
    )

    if not existing_farm:
        raise FarmNotFoundError(
            "Farm not found in this organisation."
        )

    updated_farm = farm_repository.update_farm(
        farm_id=farm_id,
        organisation_id=organisation_id,
        farm_data=farm_data,
    )

    if not updated_farm:
        raise FarmNotFoundError("Farm could not be updated.")

    return updated_farm


# --------------------------------------------------
# DEACTIVATE FARM
# --------------------------------------------------

def deactivate_farm(
    farm_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    farm_repository = FarmRepository(connection)

    existing_farm = farm_repository.get_by_id(
        farm_id=farm_id,
        organisation_id=organisation_id,
    )

    if not existing_farm:
        raise FarmNotFoundError(
            "Farm not found in this organisation."
        )

    success = farm_repository.deactivate_farm(
        farm_id=farm_id,
        organisation_id=organisation_id,
    )

    if not success:
        raise FarmNotFoundError("Farm could not be deactivated.")

    return {
        "message": "Farm deactivated successfully.",
        "farm_id": farm_id,
        "organisation_id": organisation_id,
    }
