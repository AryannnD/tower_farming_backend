
import json

from typing import Any, Optional

from app.repositories.sensor_repository import SensorRepository
from app.repositories.organization_repository import OrganizationRepository


# --------------------------------------------------
# CUSTOM EXCEPTIONS
# --------------------------------------------------

class SensorNotFoundError(Exception):
    pass


class SensorCodeAlreadyExistsError(Exception):
    pass


class OrganizationNotFoundError(Exception):
    pass


class OrganizationInactiveError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceInactiveError(Exception):
    pass


class InvalidSensorLocationError(Exception):
    pass


class NutrientTankNotFoundError(Exception):
    pass


class InvalidSensorConfigurationError(Exception):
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
# VALIDATE SENSOR LOCATION
# --------------------------------------------------

def validate_sensor_location(
    organisation_id: int,
    farm_id: Optional[int],
    tower_group_id: Optional[int],
    tower_id: Optional[int],
    connection,
    device: dict[str, Any],
) -> dict[str, Any]:

    selected_locations = [
        farm_id,
        tower_group_id,
        tower_id,
    ]

    if sum(
        location is not None
        for location in selected_locations
    ) != 1:
        raise InvalidSensorLocationError(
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
                raise InvalidSensorLocationError(
                    "Selected farm does not exist."
                )

            if row[1] != organisation_id:
                raise InvalidSensorLocationError(
                    "Selected farm does not belong to this organisation."
                )

            if not row[2]:
                raise InvalidSensorLocationError(
                    "Selected farm is inactive."
                )

            # A location-assigned device cannot manage
            # sensors directly at farm level.
            if device_group_id is not None or device_tower_id is not None:
                raise InvalidSensorLocationError(
                    "This device cannot manage sensors directly "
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
                raise InvalidSensorLocationError(
                    "Selected tower group does not exist."
                )

            if row[3] != organisation_id:
                raise InvalidSensorLocationError(
                    "Selected tower group does not belong "
                    "to this organisation."
                )

            if not row[2]:
                raise InvalidSensorLocationError(
                    "Selected tower group is inactive."
                )

            if not row[4]:
                raise InvalidSensorLocationError(
                    "Selected farm of this tower group is inactive."
                )

            # A group-assigned device can only manage
            # sensors in its own tower group.
            if device_group_id is not None:
                if device_group_id != row[0]:
                    raise InvalidSensorLocationError(
                        "This device can only manage sensors "
                        "in its assigned tower group or its child towers."
                    )

            # A tower-assigned device can only manage
            # sensors on that specific tower.
            if device_tower_id is not None:
                raise InvalidSensorLocationError(
                    "A tower-assigned device can only manage "
                    "sensors on its assigned tower."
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
                raise InvalidSensorLocationError(
                    "Selected tower does not exist."
                )

            if row[4] != organisation_id:
                raise InvalidSensorLocationError(
                    "Selected tower does not belong to this organisation."
                )

            if not row[3]:
                raise InvalidSensorLocationError(
                    "Selected tower is inactive."
                )

            if not row[5]:
                raise InvalidSensorLocationError(
                    "Selected farm of this tower is inactive."
                )

            if row[2] is None:
                raise InvalidSensorLocationError(
                    "Selected tower is not assigned to a tower group."
                )

            if row[6] is None or not row[6]:
                raise InvalidSensorLocationError(
                    "Selected tower's tower group is inactive."
                )

            if row[7] != row[1]:
                raise InvalidSensorLocationError(
                    "Selected tower and its tower group "
                    "must belong to the same farm."
                )

            # A group-assigned device can manage
            # only towers belonging to its own group.
            if device_group_id is not None:
                if device_group_id != row[2]:
                    raise InvalidSensorLocationError(
                        "Selected tower does not belong "
                        "to the device's assigned tower group."
                    )

            # A tower-assigned device can manage
            # only its own tower.
            if device_tower_id is not None:
                if device_tower_id != row[0]:
                    raise InvalidSensorLocationError(
                        "This device can only manage sensors "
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
# VALIDATE NUTRIENT TANK
# --------------------------------------------------

def validate_nutrient_tank(
    nutrient_tank_id: Optional[int],
    organisation_id: int,
    tower_group_id: Optional[int],
    connection,
):

    if nutrient_tank_id is None:
        return

    if tower_group_id is None:
        raise InvalidSensorLocationError(
            "A nutrient tank can only be assigned to a sensor "
            "located in a tower group."
        )

    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            SELECT
                NutrientTankID,
                OrganisationID,
                TowerGroupID,
                IsActive
            FROM dbo.NutrientTanks
            WHERE NutrientTankID = ?;
            """,
            (nutrient_tank_id,),
        )

        row = cursor.fetchone()

        if row is None:
            raise NutrientTankNotFoundError(
                "Selected nutrient tank does not exist."
            )

        if row[1] != organisation_id:
            raise InvalidSensorLocationError(
                "Selected nutrient tank does not belong to this organisation."
            )

        if row[2] != tower_group_id:
            raise InvalidSensorLocationError(
                "Selected nutrient tank does not belong to the selected tower group."
            )

        if not row[3]:
            raise InvalidSensorLocationError(
                "Selected nutrient tank is inactive."
            )

    finally:
        cursor.close()


# --------------------------------------------------
# VALIDATE SENSOR CODE
# --------------------------------------------------

def validate_sensor_code(
    repository: SensorRepository,
    organisation_id: int,
    sensor_code: str,
    current_sensor_id: Optional[int] = None,
):

    existing_sensor = repository.get_sensor_by_code(
        organisation_id,
        sensor_code,
    )

    if existing_sensor:

        if (
            current_sensor_id is None
            or existing_sensor["SensorID"] != current_sensor_id
        ):

            raise SensorCodeAlreadyExistsError(
                "Sensor code already exists in this organisation."
            )


# --------------------------------------------------
# VALIDATE REGISTER CONFIGURATION
# --------------------------------------------------

def validate_register_configuration(
    register_configuration,
):

    if register_configuration is None:
        return None

    if isinstance(register_configuration, dict):
        return json.dumps(register_configuration)

    if isinstance(register_configuration, str):

        try:
            parsed = json.loads(register_configuration)

            if not isinstance(parsed, dict):
                raise ValueError()

            return json.dumps(parsed)

        except (json.JSONDecodeError, ValueError):
            raise InvalidSensorConfigurationError(
                "Register configuration must contain a valid JSON object."
            )

    raise InvalidSensorConfigurationError(
        "Register configuration must be a JSON object."
    )


# --------------------------------------------------
# CREATE SENSOR
# --------------------------------------------------

def create_sensor(
    organisation_id: int,
    sensor_data: dict,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = SensorRepository(connection)

    device = validate_device(
        sensor_data["DeviceID"],
        organisation_id,
        connection,
    )

    location = validate_sensor_location(
    organisation_id=organisation_id,
    farm_id=sensor_data.get("FarmID"),
    tower_group_id=sensor_data.get("TowerGroupID"),
    tower_id=sensor_data.get("TowerID"),
    connection=connection,
    device=device,
    )

    nutrient_tank_id = sensor_data.get("NutrientTankID")

    validate_nutrient_tank(
        nutrient_tank_id=nutrient_tank_id,
        organisation_id=organisation_id,
        tower_group_id=location["TowerGroupID"],
        connection=connection,
    )

    sensor_code = sensor_data["SensorCode"].strip()
    sensor_name = sensor_data["SensorName"].strip()
    sensor_type = sensor_data["SensorType"].strip()
    measurement_parameter = sensor_data["MeasurementParameter"].strip()

    if not sensor_code or not sensor_name:
        raise ValueError(
            "Sensor code and sensor name cannot be empty."
        )

    if not sensor_type or not measurement_parameter:
        raise ValueError(
            "Sensor type and measurement parameter cannot be empty."
        )

    validate_sensor_code(
        repository,
        organisation_id,
        sensor_code,
    )

    register_configuration = validate_register_configuration(
        sensor_data.get("RegisterConfiguration")
    )

    prepared_data = {
        **sensor_data,
        "OrganisationID": organisation_id,
        "DeviceID": device["DeviceID"],
        **location,
        "NutrientTankID": nutrient_tank_id,
        "SensorName": sensor_name,
        "SensorCode": sensor_code,
        "SensorType": sensor_type,
        "MeasurementParameter": measurement_parameter,
        "RegisterConfiguration": register_configuration,
        "Status": sensor_data.get("Status", "active"),
    }

    return repository.create_sensor(prepared_data)


# --------------------------------------------------
# GET ALL SENSORS
# --------------------------------------------------

def get_sensors(
    organisation_id: int,
    connection,
    device_id: Optional[int] = None,
    farm_id: Optional[int] = None,
    tower_group_id: Optional[int] = None,
    tower_id: Optional[int] = None,
    status: Optional[str] = None,
) -> list[dict[str, Any]]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = SensorRepository(connection)

    return repository.get_all_sensors(
        organisation_id=organisation_id,
        device_id=device_id,
        farm_id=farm_id,
        tower_group_id=tower_group_id,
        tower_id=tower_id,
        status=status,
    )


# --------------------------------------------------
# GET SENSOR BY ID
# --------------------------------------------------

def get_sensor(
    sensor_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = SensorRepository(connection)

    sensor = repository.get_sensor_by_id(
        sensor_id,
        organisation_id,
    )

    if not sensor:
        raise SensorNotFoundError(
            "Sensor not found."
        )

    return sensor


# --------------------------------------------------
# UPDATE SENSOR
# --------------------------------------------------


def update_sensor(
    sensor_id: int,
    organisation_id: int,
    sensor_data: dict,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = SensorRepository(connection)

    existing_sensor = repository.get_sensor_by_id(
        sensor_id,
        organisation_id,
    )

    if not existing_sensor:
        raise SensorNotFoundError(
            "Sensor not found."
        )

    # Merge existing sensor data with requested updates.
    final_data = {
        **existing_sensor,
        **sensor_data,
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

    location = validate_sensor_location(
        organisation_id=organisation_id,
        farm_id=final_data.get("FarmID"),
        tower_group_id=final_data.get("TowerGroupID"),
        tower_id=final_data.get("TowerID"),
        connection=connection,
        device=final_device,
    )

    # ------------------------------------------
    # NUTRIENT TANK VALIDATION
    # ------------------------------------------

    validate_nutrient_tank(
        nutrient_tank_id=final_data.get("NutrientTankID"),
        organisation_id=organisation_id,
        tower_group_id=location["TowerGroupID"],
        connection=connection,
    )

    # ------------------------------------------
    # SENSOR CODE VALIDATION
    # ------------------------------------------

    final_code = final_data["SensorCode"].strip()

    if not final_code:
        raise ValueError(
            "Sensor code cannot be empty."
        )

    validate_sensor_code(
        repository,
        organisation_id,
        final_code,
        current_sensor_id=sensor_id,
    )

    # ------------------------------------------
    # VALIDATE AND NORMALISE UPDATED FIELDS
    # ------------------------------------------

    if "RegisterConfiguration" in sensor_data:
        sensor_data["RegisterConfiguration"] = (
            validate_register_configuration(
                sensor_data["RegisterConfiguration"]
            )
        )

    if "SensorName" in sensor_data:
        sensor_data["SensorName"] = (
            sensor_data["SensorName"].strip()
        )

        if not sensor_data["SensorName"]:
            raise ValueError(
                "Sensor name cannot be empty."
            )

    if "SensorCode" in sensor_data:
        sensor_data["SensorCode"] = final_code

    if "SensorType" in sensor_data:
        sensor_data["SensorType"] = (
            sensor_data["SensorType"].strip()
        )

        if not sensor_data["SensorType"]:
            raise ValueError(
                "Sensor type cannot be empty."
            )

    if "MeasurementParameter" in sensor_data:
        sensor_data["MeasurementParameter"] = (
            sensor_data["MeasurementParameter"].strip()
        )

        if not sensor_data["MeasurementParameter"]:
            raise ValueError(
                "Measurement parameter cannot be empty."
            )

    # ------------------------------------------
    # UPDATE SENSOR
    # ------------------------------------------

    return repository.update_sensor(
        sensor_id,
        organisation_id,
        sensor_data,
    )



# --------------------------------------------------
# UPDATE SENSOR STATUS
# --------------------------------------------------

def update_sensor_status(
    sensor_id: int,
    organisation_id: int,
    status: str,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = SensorRepository(connection)

    sensor = repository.update_sensor_status(
        sensor_id,
        organisation_id,
        status,
    )

    if not sensor:
        raise SensorNotFoundError(
            "Sensor not found."
        )

    return sensor


# --------------------------------------------------
# DEACTIVATE SENSOR
# --------------------------------------------------

def deactivate_sensor(
    sensor_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = SensorRepository(connection)

    sensor = repository.deactivate_sensor(
        sensor_id,
        organisation_id,
    )

    if not sensor:
        raise SensorNotFoundError(
            "Sensor not found."
        )

    return {
        "message": "Sensor deactivated successfully.",
        "sensor_id": sensor["SensorID"],
        "is_active": sensor["IsActive"],
    }
