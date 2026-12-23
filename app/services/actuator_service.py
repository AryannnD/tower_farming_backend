
from typing import Any, Optional

from app.repositories.actuator_repository import ActuatorRepository
from app.repositories.organization_repository import OrganizationRepository


# --------------------------------------------------
# CUSTOM EXCEPTIONS
# --------------------------------------------------

class ActuatorNotFoundError(Exception):
    pass


class ActuatorCodeAlreadyExistsError(Exception):
    pass


class OrganizationNotFoundError(Exception):
    pass


class OrganizationInactiveError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceInactiveError(Exception):
    pass


class InvalidActuatorLocationError(Exception):
    pass


# --------------------------------------------------
# VALIDATE ORGANISATION
# --------------------------------------------------

def validate_organisation(
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    repository = OrganizationRepository(connection)

    organisation = repository.get_by_id(organisation_id)

    if not organisation:
        raise OrganizationNotFoundError(
            "Organisation not found."
        )

    if not organisation.get("IsActive"):
        raise OrganizationInactiveError(
            "Organisation is inactive."
        )

    return organisation


# --------------------------------------------------
# VALIDATE DEVICE
# --------------------------------------------------

def validate_device(
    device_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    query = """
        SELECT
            DeviceID,
            OrganisationID,
            TowerGroupID,
            TowerID,
            Status,
            IsActive
        FROM dbo.Devices
        WHERE DeviceID = ?
          AND OrganisationID = ?;
    """

    cursor = connection.cursor()

    try:
        cursor.execute(
            query,
            (device_id, organisation_id),
        )

        row = cursor.fetchone()

        if row is None:
            raise DeviceNotFoundError(
                "Selected device does not exist in this organisation."
            )

        columns = [
            column[0]
            for column in cursor.description
        ]

        device = dict(zip(columns, row))

    finally:
        cursor.close()

    if not device["IsActive"]:
        raise DeviceInactiveError(
            "Selected device is inactive."
        )

    return device


# --------------------------------------------------
# VALIDATE ACTUATOR LOCATION
# --------------------------------------------------

def validate_actuator_location(
    organisation_id: int,
    farm_id: Optional[int],
    tower_group_id: Optional[int],
    tower_id: Optional[int],
    connection,
    device: dict[str, Any],
) -> dict[str, Optional[int]]:

    selected_locations = [
        farm_id,
        tower_group_id,
        tower_id,
    ]

    if sum(
        location is not None
        for location in selected_locations
    ) != 1:
        raise InvalidActuatorLocationError(
            "Exactly one location must be selected: "
            "Farm, Tower Group, or Tower."
        )

    device_group_id = device["TowerGroupID"]
    device_tower_id = device["TowerID"]

    cursor = connection.cursor()

    try:

        # ------------------------------------------
        # FARM VALIDATION
        # ------------------------------------------

        if farm_id is not None:

            cursor.execute(
                """
                SELECT
                    FarmID,
                    OrganisationID,
                    IsActive
                FROM dbo.Farms
                WHERE FarmID = ?;
                """,
                (farm_id,),
            )

            row = cursor.fetchone()

            if row is None:
                raise InvalidActuatorLocationError(
                    "Selected farm does not exist."
                )

            if row[1] != organisation_id:
                raise InvalidActuatorLocationError(
                    "Selected farm does not belong to this organisation."
                )

            if not row[2]:
                raise InvalidActuatorLocationError(
                    "Selected farm is inactive."
                )

            if device_group_id is not None or device_tower_id is not None:
                raise InvalidActuatorLocationError(
                    "This device cannot manage actuators directly "
                    "at farm level. Select its assigned tower group "
                    "or an allowed tower."
                )

            return {
                "FarmID": row[0],
                "TowerGroupID": None,
                "TowerID": None,
            }

        # ------------------------------------------
        # TOWER GROUP VALIDATION
        # ------------------------------------------

        if tower_group_id is not None:

            cursor.execute(
                """
                SELECT
                    TG.TowerGroupID,
                    TG.FarmID,
                    TG.IsActive,
                    F.OrganisationID,
                    F.IsActive AS FarmIsActive
                FROM dbo.TowerGroups TG
                INNER JOIN dbo.Farms F
                    ON TG.FarmID = F.FarmID
                WHERE TG.TowerGroupID = ?;
                """,
                (tower_group_id,),
            )

            row = cursor.fetchone()

            if row is None:
                raise InvalidActuatorLocationError(
                    "Selected tower group does not exist."
                )

            if row[3] != organisation_id:
                raise InvalidActuatorLocationError(
                    "Selected tower group does not belong "
                    "to this organisation."
                )

            if not row[2]:
                raise InvalidActuatorLocationError(
                    "Selected tower group is inactive."
                )

            if not row[4]:
                raise InvalidActuatorLocationError(
                    "Selected farm of this tower group is inactive."
                )

            if device_group_id is not None:
                if device_group_id != row[0]:
                    raise InvalidActuatorLocationError(
                        "This device can only manage actuators "
                        "in its assigned tower group or its child towers."
                    )

            if device_tower_id is not None:
                raise InvalidActuatorLocationError(
                    "A tower-assigned device can only manage "
                    "actuators on its assigned tower."
                )

            return {
                "FarmID": None,
                "TowerGroupID": row[0],
                "TowerID": None,
            }

        # ------------------------------------------
        # TOWER VALIDATION
        # ------------------------------------------

        if tower_id is not None:

            cursor.execute(
                """
                SELECT
                    T.TowerID,
                    T.FarmID,
                    T.TowerGroupID,
                    T.IsActive,
                    F.OrganisationID,
                    F.IsActive AS FarmIsActive,
                    TG.IsActive AS TowerGroupIsActive,
                    TG.FarmID AS TowerGroupFarmID
                FROM dbo.Towers T
                INNER JOIN dbo.Farms F
                    ON T.FarmID = F.FarmID
                LEFT JOIN dbo.TowerGroups TG
                    ON T.TowerGroupID = TG.TowerGroupID
                WHERE T.TowerID = ?;
                """,
                (tower_id,),
            )

            row = cursor.fetchone()

            if row is None:
                raise InvalidActuatorLocationError(
                    "Selected tower does not exist."
                )

            if row[4] != organisation_id:
                raise InvalidActuatorLocationError(
                    "Selected tower does not belong to this organisation."
                )

            if not row[3]:
                raise InvalidActuatorLocationError(
                    "Selected tower is inactive."
                )

            if not row[5]:
                raise InvalidActuatorLocationError(
                    "Selected farm of this tower is inactive."
                )

            if row[2] is None:
                raise InvalidActuatorLocationError(
                    "Selected tower is not assigned to a tower group."
                )

            if row[6] is None or not row[6]:
                raise InvalidActuatorLocationError(
                    "Selected tower's tower group is inactive."
                )

            if row[7] != row[1]:
                raise InvalidActuatorLocationError(
                    "Selected tower and its tower group "
                    "must belong to the same farm."
                )

            if device_group_id is not None:
                if device_group_id != row[2]:
                    raise InvalidActuatorLocationError(
                        "Selected tower does not belong "
                        "to the device's assigned tower group."
                    )

            if device_tower_id is not None:
                if device_tower_id != row[0]:
                    raise InvalidActuatorLocationError(
                        "This device can only manage actuators "
                        "on its assigned tower."
                    )

            return {
                "FarmID": None,
                "TowerGroupID": None,
                "TowerID": row[0],
            }

    finally:
        cursor.close()


# --------------------------------------------------
# VALIDATE ACTUATOR CODE
# --------------------------------------------------

def validate_actuator_code(
    repository: ActuatorRepository,
    organisation_id: int,
    actuator_code: str,
    current_actuator_id: Optional[int] = None,
):

    existing_actuator = repository.get_actuator_by_code(
        organisation_id,
        actuator_code,
    )

    if existing_actuator:

        if (
            current_actuator_id is None
            or existing_actuator["ActuatorID"] != current_actuator_id
        ):
            raise ActuatorCodeAlreadyExistsError(
                "Actuator code already exists in this organisation."
            )


# --------------------------------------------------
# CREATE ACTUATOR
# --------------------------------------------------

def create_actuator(
    organisation_id: int,
    actuator_data: dict,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = ActuatorRepository(connection)

    device = validate_device(
        actuator_data["DeviceID"],
        organisation_id,
        connection,
    )

    location = validate_actuator_location(
        organisation_id=organisation_id,
        farm_id=actuator_data.get("FarmID"),
        tower_group_id=actuator_data.get("TowerGroupID"),
        tower_id=actuator_data.get("TowerID"),
        connection=connection,
        device=device,
    )

    actuator_name = actuator_data["ActuatorName"].strip()
    actuator_code = actuator_data["ActuatorCode"].strip()
    actuator_type = actuator_data["ActuatorType"].strip()

    if not actuator_name:
        raise ValueError("Actuator name cannot be empty.")

    if not actuator_code:
        raise ValueError("Actuator code cannot be empty.")

    if not actuator_type:
        raise ValueError("Actuator type cannot be empty.")

    validate_actuator_code(
        repository,
        organisation_id,
        actuator_code,
    )

    prepared_data = {
        **actuator_data,
        "OrganisationID": organisation_id,
        "DeviceID": device["DeviceID"],
        **location,
        "ActuatorName": actuator_name,
        "ActuatorCode": actuator_code,
        "ActuatorType": actuator_type,
        "Status": actuator_data.get("Status", "inactive"),
    }

    return repository.create_actuator(prepared_data)


# --------------------------------------------------
# GET ALL ACTUATORS
# --------------------------------------------------

def get_actuators(
    organisation_id: int,
    connection,
    device_id: Optional[int] = None,
    farm_id: Optional[int] = None,
    tower_group_id: Optional[int] = None,
    tower_id: Optional[int] = None,
    actuator_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = ActuatorRepository(connection)

    return repository.get_all_actuators(
        organisation_id=organisation_id,
        device_id=device_id,
        farm_id=farm_id,
        tower_group_id=tower_group_id,
        tower_id=tower_id,
        actuator_type=actuator_type,
        status=status,
        limit=limit,
        offset=offset,
    )


# --------------------------------------------------
# GET ACTUATOR BY ID
# --------------------------------------------------

def get_actuator(
    actuator_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = ActuatorRepository(connection)

    actuator = repository.get_actuator_by_id(
        actuator_id,
        organisation_id,
    )

    if not actuator:
        raise ActuatorNotFoundError(
            "Actuator not found."
        )

    return actuator


# --------------------------------------------------
# UPDATE ACTUATOR
# --------------------------------------------------

def update_actuator(
    actuator_id: int,
    organisation_id: int,
    actuator_data: dict,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = ActuatorRepository(connection)

    existing_actuator = repository.get_actuator_by_id(
        actuator_id,
        organisation_id,
    )

    if not existing_actuator:
        raise ActuatorNotFoundError(
            "Actuator not found."
        )

    # Merge existing actuator data with requested updates.
    final_data = {
        **existing_actuator,
        **actuator_data,
    }

    # ------------------------------------------
    # DEVICE VALIDATION
    # ------------------------------------------

    final_device = validate_device(
        final_data["DeviceID"],
        organisation_id,
        connection,
    )

    # ------------------------------------------
    # LOCATION VALIDATION
    # ------------------------------------------

    location = validate_actuator_location(
        organisation_id=organisation_id,
        farm_id=final_data.get("FarmID"),
        tower_group_id=final_data.get("TowerGroupID"),
        tower_id=final_data.get("TowerID"),
        connection=connection,
        device=final_device,
    )

    # ------------------------------------------
    # ACTUATOR CODE VALIDATION
    # ------------------------------------------

    final_code = final_data["ActuatorCode"].strip()

    if not final_code:
        raise ValueError(
            "Actuator code cannot be empty."
        )

    validate_actuator_code(
        repository,
        organisation_id,
        final_code,
        current_actuator_id=actuator_id,
    )

    # ------------------------------------------
    # NORMALISE UPDATED FIELDS
    # ------------------------------------------

    update_data = dict(actuator_data)

    if "ActuatorName" in update_data:
        update_data["ActuatorName"] = (
            update_data["ActuatorName"].strip()
        )

        if not update_data["ActuatorName"]:
            raise ValueError(
                "Actuator name cannot be empty."
            )

    if "ActuatorCode" in update_data:
        update_data["ActuatorCode"] = final_code

    if "ActuatorType" in update_data:
        update_data["ActuatorType"] = (
            update_data["ActuatorType"].strip()
        )

        if not update_data["ActuatorType"]:
            raise ValueError(
                "Actuator type cannot be empty."
            )

    # If location or device assignment is being changed,
    # persist the fully validated location values.
    location_fields = {
        "DeviceID",
        "FarmID",
        "TowerGroupID",
        "TowerID",
    }

    if location_fields.intersection(update_data):
        update_data["DeviceID"] = final_device["DeviceID"]
        update_data.update(location)

    # ------------------------------------------
    # UPDATE ACTUATOR
    # ------------------------------------------

    updated_actuator = repository.update_actuator(
        actuator_id,
        organisation_id,
        update_data,
    )

    if not updated_actuator:
        raise ActuatorNotFoundError(
            "Actuator not found."
        )

    return updated_actuator


# --------------------------------------------------
# UPDATE ACTUATOR STATUS
# --------------------------------------------------

def update_actuator_status(
    actuator_id: int,
    organisation_id: int,
    status: str,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = ActuatorRepository(connection)

    actuator = repository.update_actuator_status(
        actuator_id,
        organisation_id,
        status,
    )

    if not actuator:
        raise ActuatorNotFoundError(
            "Actuator not found."
        )

    return actuator


# --------------------------------------------------
# DEACTIVATE ACTUATOR
# --------------------------------------------------

def deactivate_actuator(
    actuator_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = ActuatorRepository(connection)

    actuator = repository.deactivate_actuator(
        actuator_id,
        organisation_id,
    )

    if not actuator:
        raise ActuatorNotFoundError(
            "Actuator not found."
        )

    return {
        "message": "Actuator deactivated successfully.",
        "actuator_id": actuator["ActuatorID"],
        "is_active": actuator["IsActive"],
    }
