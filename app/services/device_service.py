
from typing import Any, Optional

from app.repositories.base import BaseRepository
from app.repositories.device_repository import DeviceRepository
from app.repositories.organization_repository import OrganizationRepository


# --------------------------------------------------
# CUSTOM EXCEPTIONS
# --------------------------------------------------

class DeviceNotFoundError(Exception):
    pass


class DeviceCodeAlreadyExistsError(Exception):
    pass


class MQTTClientIDAlreadyExistsError(Exception):
    pass


class OrganizationNotFoundError(Exception):
    pass


class OrganizationInactiveError(Exception):
    pass


class InvalidDeviceAssignmentError(Exception):
    pass


# --------------------------------------------------
# VALIDATE ORGANISATION
# --------------------------------------------------

def validate_organisation(
    organisation_id: int,
    connection,
):
    organization_repository = OrganizationRepository(connection)

    organization = organization_repository.get_by_id(
        organisation_id
    )

    if not organization:
        raise OrganizationNotFoundError(
            "Organisation not found."
        )

    if not organization["IsActive"]:
        raise OrganizationInactiveError(
            "Organisation is inactive."
        )

    return organization


# --------------------------------------------------
# VALIDATE DEVICE ASSIGNMENT
# --------------------------------------------------

def validate_device_assignment(
    organisation_id: int,
    tower_id: Optional[int],
    tower_group_id: Optional[int],
    connection,
):
    """
    Validate that a device belongs to either a tower
    or a tower group, and that the selected resource
    belongs to the same organisation.
    """

    if tower_id is not None and tower_group_id is not None:
        raise InvalidDeviceAssignmentError(
            "A device cannot be assigned to both "
            "a tower and a tower group."
        )

    repository = BaseRepository(connection)

    # ----------------------------------------------
    # VALIDATE TOWER
    # ----------------------------------------------

    if tower_id is not None:

        query = """
            SELECT
                T.TowerID,
                T.IsActive,
                F.OrganisationID,
                F.IsActive AS FarmIsActive
            FROM dbo.Towers T
            INNER JOIN dbo.Farms F
                ON T.FarmID = F.FarmID
            WHERE T.TowerID = ?;
        """

        tower = repository.fetch_one(
            query,
            (tower_id,),
        )

        if not tower:
            raise InvalidDeviceAssignmentError(
                "Tower not found."
            )

        if not tower["IsActive"]:
            raise InvalidDeviceAssignmentError(
                "Selected tower is inactive."
            )

        if not tower["FarmIsActive"]:
            raise InvalidDeviceAssignmentError(
                "The farm associated with this tower is inactive."
            )

        if tower["OrganisationID"] != organisation_id:
            raise InvalidDeviceAssignmentError(
                "Selected tower does not belong "
                "to this organisation."
            )

    # ----------------------------------------------
    # VALIDATE TOWER GROUP
    # ----------------------------------------------

    if tower_group_id is not None:

        query = """
            SELECT
                TG.TowerGroupID,
                TG.IsActive,
                F.OrganisationID,
                F.IsActive AS FarmIsActive
            FROM dbo.TowerGroups TG
            INNER JOIN dbo.Farms F
                ON TG.FarmID = F.FarmID
            WHERE TG.TowerGroupID = ?;
        """

        tower_group = repository.fetch_one(
            query,
            (tower_group_id,),
        )

        if not tower_group:
            raise InvalidDeviceAssignmentError(
                "Tower group not found."
            )

        if not tower_group["IsActive"]:
            raise InvalidDeviceAssignmentError(
                "Selected tower group is inactive."
            )

        if not tower_group["FarmIsActive"]:
            raise InvalidDeviceAssignmentError(
                "The farm associated with this tower group "
                "is inactive."
            )

        if tower_group["OrganisationID"] != organisation_id:
            raise InvalidDeviceAssignmentError(
                "Selected tower group does not belong "
                "to this organisation."
            )


# --------------------------------------------------
# VALIDATE UNIQUE DEVICE CODE
# --------------------------------------------------

def validate_device_code(
    organisation_id: int,
    device_code: str,
    device_repository: DeviceRepository,
    current_device_id: Optional[int] = None,
):
    device_code = device_code.strip()

    existing_device = device_repository.get_device_by_code(
        organisation_id,
        device_code,
    )

    if (
        existing_device
        and existing_device["DeviceID"] != current_device_id
    ):
        raise DeviceCodeAlreadyExistsError(
            "This device code is already registered "
            "in this organisation."
        )


# --------------------------------------------------
# VALIDATE UNIQUE MQTT CLIENT ID
# --------------------------------------------------

def validate_mqtt_client_id(
    mqtt_client_id: Optional[str],
    device_repository: DeviceRepository,
    current_device_id: Optional[int] = None,
):
    if not mqtt_client_id:
        return

    mqtt_client_id = mqtt_client_id.strip()

    if not mqtt_client_id:
        return

    existing_device = (
        device_repository.get_device_by_mqtt_client_id(
            mqtt_client_id
        )
    )

    if (
        existing_device
        and existing_device["DeviceID"] != current_device_id
    ):
        raise MQTTClientIDAlreadyExistsError(
            "This MQTT client ID is already assigned "
            "to another device."
        )


# --------------------------------------------------
# CREATE DEVICE
# --------------------------------------------------

def create_device(
    organisation_id: int,
    device_data: dict[str, Any],
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    device_repository = DeviceRepository(connection)

    device_code = device_data["DeviceCode"].strip()

    device_name = device_data["DeviceName"].strip()

    device_type = device_data["DeviceType"].strip()

    if not device_name or not device_code or not device_type:
        raise ValueError(
            "Device name, code and type cannot be empty."
        )

    tower_id = device_data.get("TowerID")

    tower_group_id = device_data.get("TowerGroupID")

    validate_device_assignment(
        organisation_id=organisation_id,
        tower_id=tower_id,
        tower_group_id=tower_group_id,
        connection=connection,
    )

    validate_device_code(
        organisation_id,
        device_code,
        device_repository,
    )

    mqtt_client_id = device_data.get("MQTTClientID")

    if mqtt_client_id is not None:
        mqtt_client_id = mqtt_client_id.strip() or None

    validate_mqtt_client_id(
        mqtt_client_id,
        device_repository,
    )

    device_data["OrganisationID"] = organisation_id
    device_data["DeviceName"] = device_name
    device_data["DeviceCode"] = device_code
    device_data["DeviceType"] = device_type
    device_data["MQTTClientID"] = mqtt_client_id
    device_data["Status"] = device_data.get(
        "Status",
        "planned",
    )
    device_data["IsActive"] = True

    return device_repository.create_device(device_data)


# --------------------------------------------------
# GET ALL DEVICES
# --------------------------------------------------

def get_devices(
    organisation_id: int,
    connection,
    tower_id: Optional[int] = None,
    tower_group_id: Optional[int] = None,
    status: Optional[str] = None,
) -> list[dict[str, Any]]:

    validate_organisation(
        organisation_id,
        connection,
    )

    if tower_id is not None and tower_group_id is not None:
        raise InvalidDeviceAssignmentError(
            "Filter by either tower or tower group, not both."
        )

    if tower_id is not None or tower_group_id is not None:
        validate_device_assignment(
            organisation_id,
            tower_id,
            tower_group_id,
            connection,
        )

    device_repository = DeviceRepository(connection)

    return device_repository.get_all_devices(
        organisation_id=organisation_id,
        tower_id=tower_id,
        tower_group_id=tower_group_id,
        status=status,
    )


# --------------------------------------------------
# GET DEVICE BY ID
# --------------------------------------------------

def get_device(
    device_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    device_repository = DeviceRepository(connection)

    device = device_repository.get_device_by_id(
        device_id,
        organisation_id,
    )

    if not device:
        raise DeviceNotFoundError(
            "Device not found in this organisation."
        )

    return device


# --------------------------------------------------
# UPDATE DEVICE
# --------------------------------------------------

def update_device(
    device_id: int,
    organisation_id: int,
    device_data: dict[str, Any],
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    device_repository = DeviceRepository(connection)

    existing_device = device_repository.get_device_by_id(
        device_id,
        organisation_id,
    )

    if not existing_device:
        raise DeviceNotFoundError(
            "Device not found in this organisation."
        )

    # Validate the final assignment, not just the
    # fields included in the update request.

    final_tower_id = device_data.get(
        "TowerID",
        existing_device["TowerID"],
    )

    final_tower_group_id = device_data.get(
        "TowerGroupID",
        existing_device["TowerGroupID"],
    )

    validate_device_assignment(
        organisation_id,
        final_tower_id,
        final_tower_group_id,
        connection,
    )

    if "DeviceCode" in device_data:
        device_code = device_data["DeviceCode"]

        if device_code is not None:
            device_code = device_code.strip()

            if not device_code:
                raise ValueError(
                    "Device code cannot be empty."
                )

            validate_device_code(
                organisation_id,
                device_code,
                device_repository,
                current_device_id=device_id,
            )

            device_data["DeviceCode"] = device_code

    if "DeviceName" in device_data:
        if not device_data["DeviceName"].strip():
            raise ValueError(
                "Device name cannot be empty."
            )

        device_data["DeviceName"] = (
            device_data["DeviceName"].strip()
        )

    if "DeviceType" in device_data:
        if not device_data["DeviceType"].strip():
            raise ValueError(
                "Device type cannot be empty."
            )

        device_data["DeviceType"] = (
            device_data["DeviceType"].strip()
        )

    if "MQTTClientID" in device_data:
        mqtt_client_id = device_data["MQTTClientID"]

        if mqtt_client_id is not None:
            mqtt_client_id = mqtt_client_id.strip() or None

        validate_mqtt_client_id(
            mqtt_client_id,
            device_repository,
            current_device_id=device_id,
        )

        device_data["MQTTClientID"] = mqtt_client_id

    updated_device = device_repository.update_device(
        device_id=device_id,
        organisation_id=organisation_id,
        device_data=device_data,
    )

    if not updated_device:
        raise DeviceNotFoundError(
            "Device could not be updated."
        )

    return updated_device


# --------------------------------------------------
# UPDATE DEVICE STATUS
# --------------------------------------------------

def update_device_status(
    device_id: int,
    organisation_id: int,
    status: str,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    device_repository = DeviceRepository(connection)

    updated_device = device_repository.update_device_status(
        device_id=device_id,
        organisation_id=organisation_id,
        status=status,
    )

    if not updated_device:
        raise DeviceNotFoundError(
            "Device not found in this organisation."
        )

    return updated_device


# --------------------------------------------------
# DEACTIVATE DEVICE
# --------------------------------------------------

def deactivate_device(
    device_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    device_repository = DeviceRepository(connection)

    deactivated_device = device_repository.deactivate_device(
        device_id=device_id,
        organisation_id=organisation_id,
    )

    if not deactivated_device:
        raise DeviceNotFoundError(
            "Device not found or already deactivated."
        )

    return deactivated_device
