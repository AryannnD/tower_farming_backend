
from datetime import datetime
from typing import Any, Optional

from app.db.mongodb import get_database
from app.repositories.telemetry_repository import TelemetryRepository
from app.simulators.sensor_simulator import simulate_organisation_sensors


def get_telemetry_repository() -> TelemetryRepository:
    """
    Create a telemetry repository using the configured MongoDB database.
    """

    database = get_database()

    return TelemetryRepository(database)


def initialize_telemetry_storage() -> None:
    """
    Initialize MongoDB telemetry indexes.
    """

    repository = get_telemetry_repository()
    repository.create_indexes()


def save_telemetry_readings(
    readings: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Save multiple telemetry readings in MongoDB.
    """

    if not readings:
        return {
            "inserted_count": 0,
            "inserted_ids": [],
        }

    for reading in readings:
        required_fields = [
            "organisation_id",
            "device_id",
            "sensor_id",
            "measurement_parameter",
            "value",
            "timestamp",
        ]

        missing_fields = [
            field for field in required_fields
            if field not in reading
        ]

        if missing_fields:
            raise ValueError(
                f"Telemetry reading is missing required fields: "
                f"{', '.join(missing_fields)}"
            )

    repository = get_telemetry_repository()

    inserted_ids = repository.insert_many(readings)

    return {
        "inserted_count": len(inserted_ids),
        "inserted_ids": inserted_ids,
    }


def generate_and_store_simulated_readings(
    organisation_id: int,
    scenario_name: str = "normal",
) -> dict[str, Any]:
    """
    Generate simulated readings for all supported active sensors
    in an organisation using the selected scenario and save them
    to MongoDB.
    """

    if organisation_id <= 0:
        raise ValueError(
            "Organisation ID must be greater than zero."
        )

    readings = simulate_organisation_sensors(
        organisation_id=organisation_id,
        scenario_name=scenario_name,
    )

    if not readings:
        return {
            "organisation_id": organisation_id,
            "scenario": scenario_name,
            "generated_count": 0,
            "inserted_count": 0,
            "message": "No supported active sensors found.",
        }

    storage_result = save_telemetry_readings(readings)

    return {
        "organisation_id": organisation_id,
        "scenario": scenario_name,
        "generated_count": len(readings),
        "inserted_count": storage_result["inserted_count"],
        "inserted_ids": storage_result["inserted_ids"],
        "message": "Simulated telemetry saved successfully.",
    }


def get_telemetry_readings(
    organisation_id: int,
    device_id: Optional[int] = None,
    sensor_id: Optional[int] = None,
    farm_id: Optional[int] = None,
    tower_group_id: Optional[int] = None,
    tower_id: Optional[int] = None,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """
    Retrieve telemetry readings from MongoDB using filters.
    """

    if organisation_id <= 0:
        raise ValueError(
            "Organisation ID must be greater than zero."
        )

    optional_ids = {
        "Device ID": device_id,
        "Sensor ID": sensor_id,
        "Farm ID": farm_id,
        "Tower Group ID": tower_group_id,
        "Tower ID": tower_id,
    }

    for field_name, field_value in optional_ids.items():
        if field_value is not None and field_value <= 0:
            raise ValueError(
                f"{field_name} must be greater than zero."
            )

    if limit < 1 or limit > 1000:
        raise ValueError(
            "Limit must be between 1 and 1000."
        )

    if from_date and to_date and from_date > to_date:
        raise ValueError(
            "From date cannot be later than to date."
        )

    repository = get_telemetry_repository()

    return repository.get_readings(
        organisation_id=organisation_id,
        device_id=device_id,
        sensor_id=sensor_id,
        farm_id=farm_id,
        tower_group_id=tower_group_id,
        tower_id=tower_id,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
    )


def count_telemetry_readings(
    organisation_id: int,
    device_id: Optional[int] = None,
    sensor_id: Optional[int] = None,
    farm_id: Optional[int] = None,
    tower_group_id: Optional[int] = None,
    tower_id: Optional[int] = None,
) -> int:
    """
    Count telemetry readings using organisation,
    farm, tower group, tower, device and sensor filters.
    """

    if organisation_id <= 0:
        raise ValueError(
            "Organisation ID must be greater than zero."
        )

    optional_ids = {
        "Device ID": device_id,
        "Sensor ID": sensor_id,
        "Farm ID": farm_id,
        "Tower Group ID": tower_group_id,
        "Tower ID": tower_id,
    }

    for field_name, field_value in optional_ids.items():
        if field_value is not None and field_value <= 0:
            raise ValueError(
                f"{field_name} must be greater than zero."
            )

    repository = get_telemetry_repository()

    return repository.count_readings(
        organisation_id=organisation_id,
        device_id=device_id,
        sensor_id=sensor_id,
        farm_id=farm_id,
        tower_group_id=tower_group_id,
        tower_id=tower_id,
    )
