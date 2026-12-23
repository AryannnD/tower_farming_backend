
import hashlib
import json
import logging
import math
import re

from datetime import datetime, timezone
from typing import Any

from app.db.sql_server import get_sql_server_connection
from app.repositories.base import BaseRepository
from app.repositories.device_repository import DeviceRepository
from app.repositories.sensor_repository import SensorRepository
from app.services.device_service import validate_organisation
from app.services.telemetry_service import get_telemetry_repository


logger = logging.getLogger(__name__)


TOPIC_PATTERN = re.compile(
    r"^tower-farming/org/([1-9][0-9]*)/"
    r"device/([1-9][0-9]*)/telemetry$"
)


def parse_telemetry_topic(topic: str) -> tuple[int, int]:
    """Extract organisation and device IDs from an MQTT topic."""

    match = TOPIC_PATTERN.fullmatch(topic)

    if not match:
        raise ValueError("Invalid MQTT telemetry topic.")

    return int(match.group(1)), int(match.group(2))


def parse_timestamp(value: Any) -> datetime:
    """Parse an ISO-8601 timestamp and normalize it to UTC."""

    if not isinstance(value, str):
        raise ValueError("Timestamp must be an ISO-8601 string.")

    try:
        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ValueError("Invalid telemetry timestamp.") from exc

    if timestamp.tzinfo is None:
        raise ValueError("Timestamp must include a timezone.")

    return timestamp.astimezone(timezone.utc)


def generate_idempotency_key(
    organisation_id: int,
    device_id: int,
    sensor_id: int,
    parameter: str,
    value: int | float,
    unit: str,
    timestamp: datetime,
) -> str:
    """
    Generate a deterministic SHA-256 fingerprint.

    Identical telemetry messages produce the same key.
    """

    fingerprint_data = {
        "organisation_id": organisation_id,
        "device_id": device_id,
        "sensor_id": sensor_id,
        "measurement_parameter": parameter,
        "value": value,
        "unit": unit,
        "timestamp": timestamp.isoformat(),
    }

    serialized_data = json.dumps(
        fingerprint_data,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )

    return hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()


def process_mqtt_telemetry(
    topic: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """
    Validate an incoming MQTT reading against SQL Server
    and store verified telemetry in MongoDB.

    Duplicate messages are ignored using an idempotency key.
    """

    organisation_id, device_id = parse_telemetry_topic(topic)

    required_fields = {
        "sensor_id",
        "measurement_parameter",
        "value",
        "unit",
        "timestamp",
    }

    missing_fields = required_fields - payload.keys()

    if missing_fields:
        raise ValueError(
            "Missing MQTT telemetry fields: "
            + ", ".join(sorted(missing_fields))
        )

    sensor_id = payload["sensor_id"]
    parameter = payload["measurement_parameter"]
    unit = payload["unit"]
    value = payload["value"]

    if (
        isinstance(sensor_id, bool)
        or not isinstance(sensor_id, int)
        or sensor_id <= 0
    ):
        raise ValueError("Invalid sensor ID.")

    if not isinstance(parameter, str) or not parameter.strip():
        raise ValueError("Invalid measurement parameter.")

    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("Invalid measurement unit.")

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Sensor value must be numeric.")

    if not math.isfinite(value):
        raise ValueError("Sensor value must be finite.")

    timestamp = parse_timestamp(payload["timestamp"])

    connection = None

    try:
        connection = get_sql_server_connection()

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
            raise ValueError(
                "Device not found, inactive, or not registered "
                "under this organisation."
            )

        sensor_repository = SensorRepository(connection)

        sensor = sensor_repository.get_sensor_by_id(
            sensor_id,
            organisation_id,
        )

        if not sensor:
            raise ValueError(
                "Sensor not found, inactive, or not registered "
                "under this organisation."
            )

        if sensor["DeviceID"] != device_id:
            raise ValueError(
                "Sensor does not belong to the publishing device."
            )

        if sensor["Status"] != "active":
            raise ValueError("Sensor is not active.")

        if sensor["MeasurementParameter"] != parameter:
            raise ValueError(
                "Measurement parameter does not match "
                "the registered sensor."
            )

        registered_unit = sensor["MeasurementUnit"]

        if registered_unit != unit:
            raise ValueError(
                "Measurement unit does not match "
                "the registered sensor."
            )

        location_repository = BaseRepository(connection)

        location_query = """
            SELECT
                COALESCE(
                    S.FarmID,
                    TG.FarmID,
                    T.FarmID
                ) AS FarmID
            FROM dbo.Sensors S
            LEFT JOIN dbo.TowerGroups TG
                ON S.TowerGroupID = TG.TowerGroupID
            LEFT JOIN dbo.Towers T
                ON S.TowerID = T.TowerID
            WHERE S.SensorID = ?
              AND S.OrganisationID = ?;
        """

        location = location_repository.fetch_one(
            location_query,
            (sensor_id, organisation_id),
        )

        if not location:
            raise ValueError("Could not resolve sensor location.")

        # Update device heartbeat after successful validation.
        heartbeat_result = device_repository.mark_device_online(
            device_id=device_id,
            organisation_id=organisation_id,
        )

        if not heartbeat_result:
            raise ValueError(
                "Could not update device heartbeat."
            )

        # Generate a deterministic duplicate-protection key.
        idempotency_key = generate_idempotency_key(
            organisation_id=organisation_id,
            device_id=device_id,
            sensor_id=sensor_id,
            parameter=parameter,
            value=value,
            unit=unit,
            timestamp=timestamp,
        )

        reading = {
            "organisation_id": organisation_id,
            "farm_id": location["FarmID"],
            "tower_group_id": sensor["TowerGroupID"],
            "tower_id": sensor["TowerID"],
            "device_id": device_id,
            "sensor_id": sensor_id,
            "sensor_code": sensor["SensorCode"],
            "sensor_name": sensor["SensorName"],
            "measurement_parameter": parameter,
            "value": value,
            "unit": unit,
            "timestamp": timestamp,
            "data_source": "mqtt",
            "is_simulated": False,
            "idempotency_key": idempotency_key,
        }

        # Insert only if this fingerprint has not been stored.
        storage_result = (
            get_telemetry_repository().insert_one_if_new(reading)
        )

        if storage_result["duplicate"]:
            logger.info(
                "Duplicate MQTT telemetry ignored. "
                "Organisation: %s, Device: %s, Sensor: %s",
                organisation_id,
                device_id,
                sensor_id,
            )

            return {
                "organisation_id": organisation_id,
                "device_id": device_id,
                "sensor_id": sensor_id,
                "inserted_count": 0,
                "duplicate": True,
                "message": "Duplicate MQTT telemetry ignored.",
            }

        logger.info(
            "MQTT telemetry stored successfully. "
            "Organisation: %s, Device: %s, Sensor: %s",
            organisation_id,
            device_id,
            sensor_id,
        )

        return {
            "organisation_id": organisation_id,
            "device_id": device_id,
            "sensor_id": sensor_id,
            "inserted_count": 1,
            "duplicate": False,
            "message": "MQTT telemetry stored successfully.",
        }

    finally:
        if connection is not None:
            connection.close()
