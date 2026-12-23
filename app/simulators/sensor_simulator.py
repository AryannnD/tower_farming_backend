
import random
from datetime import datetime, timezone
from typing import Any

from app.db.sql_server import get_sql_server_connection
from app.db.mongodb import get_database
from app.simulators.scenarios import get_scenario, SCENARIOS



SIMULATION_RANGES = {
    "air_temperature": {
        "min": 0.0,
        "max": 60.0,
        "unit": "°C",
        "precision": 2,
        "max_change": 0.5,
    },
    "relative_humidity": {
        "min": 0.0,
        "max": 100.0,
        "unit": "%RH",
        "precision": 2,
        "max_change": 1.5,
    },
    "co2_concentration": {
        "min": 0,
        "max": 5000,
        "unit": "ppm",
        "precision": 0,
        "max_change": 50,
    },
}



def discover_active_sensors(
    organisation_id: int,
) -> list[dict[str, Any]]:
    """
    Discover active sensors and their active parent devices
    from Azure SQL Server.

    Derive FarmID from TowerGroups when Sensors.FarmID is NULL.
    """

    connection = None
    cursor = None

    try:
        connection = get_sql_server_connection()
        cursor = connection.cursor()

        query = """
            SELECT
                S.SensorID,
                S.OrganisationID,
                S.DeviceID,

                COALESCE(
                    S.FarmID,
                    TG.FarmID
                ) AS FarmID,

                S.TowerGroupID,
                S.TowerID,
                S.SensorName,
                S.SensorCode,
                S.SensorType,
                S.MeasurementParameter,
                S.MeasurementUnit,
                S.Status AS SensorStatus,
                D.DeviceName,
                D.DeviceCode,
                D.Status AS DeviceStatus

            FROM dbo.Sensors AS S

            INNER JOIN dbo.Devices AS D
                ON S.DeviceID = D.DeviceID
                AND S.OrganisationID = D.OrganisationID

            LEFT JOIN dbo.TowerGroups AS TG
                ON S.TowerGroupID = TG.TowerGroupID
                AND S.OrganisationID = (
                    SELECT F.OrganisationID
                    FROM dbo.Farms AS F
                    WHERE F.FarmID = TG.FarmID
                )

            WHERE
                S.OrganisationID = ?
                AND S.IsActive = 1
                AND S.Status = 'active'
                AND D.IsActive = 1
        """

        cursor.execute(query, (organisation_id,))

        columns = [column[0] for column in cursor.description]

        sensors = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

        return sensors

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


def get_previous_sensor_value(
    organisation_id: int,
    sensor_id: int,
) -> float | None:
    """
    Retrieve the most recent simulated telemetry value
    for a sensor from MongoDB.
    """

    database = get_database()
    collection = database["telemetry_readings"]

    previous_reading = collection.find_one(
        {
            "organisation_id": organisation_id,
            "sensor_id": sensor_id,
            "is_simulated": True,
        },
        sort=[("timestamp", -1)],
        projection={"value": 1},
    )

    if previous_reading is None:
        return None

    value = previous_reading.get("value")

    if not isinstance(value, (int, float)):
        return None

    return float(value)



def generate_sensor_value(
    measurement_parameter: str,
    previous_value: float | None = None,
    scenario_name: str = "normal",
) -> float | int | None:
    """
    Generate a gradual sensor value based on the selected
    environmental scenario.

    Values transition gradually towards the scenario target
    without jumping immediately to its boundaries.
    """

    if scenario_name not in SCENARIOS:
        raise ValueError(
            f"Invalid scenario: {scenario_name}"
        )

    scenario = get_scenario(scenario_name)

    scenario_configuration = scenario["parameters"].get(
        measurement_parameter
    )

    if scenario_configuration is None:
        return None

    default_configuration = SIMULATION_RANGES.get(
        measurement_parameter
    )

    if default_configuration is None:
        return None

    target_min = scenario_configuration["min"]
    target_max = scenario_configuration["max"]
    max_change = scenario_configuration["max_change"]

    # Physical simulation boundaries, independent of scenario.
    physical_min = default_configuration["min"]
    physical_max = default_configuration["max"]

    precision = default_configuration["precision"]

    target = random.uniform(target_min, target_max)

    if previous_value is None:
        value = target

    else:
        difference = target - previous_value

        change = max(
            -max_change,
            min(max_change, difference),
        )

        # Small random variation for realistic readings.
        change += random.uniform(
            -max_change * 0.15,
            max_change * 0.15,
        )

        value = previous_value + change

    # Clamp only to physical limits, not scenario limits.
    value = max(
        physical_min,
        min(physical_max, value),
    )

    rounded_value = round(value, precision)

    if precision == 0:
        return int(rounded_value)

    return rounded_value



def simulate_sensor_reading(
    sensor: dict[str, Any],
    scenario_name: str = "normal",
) -> dict[str, Any] | None:
    """
    Generate one simulated telemetry reading for a sensor.
    """

    measurement_parameter = sensor["MeasurementParameter"]

    previous_value = get_previous_sensor_value(
        organisation_id=sensor["OrganisationID"],
        sensor_id=sensor["SensorID"],
    )

    value = generate_sensor_value(
        measurement_parameter=measurement_parameter,
        previous_value=previous_value,
        scenario_name=scenario_name,
    )

    if value is None:
        return None

    configuration = SIMULATION_RANGES[measurement_parameter]

    return {
        "organisation_id": sensor["OrganisationID"],
        "farm_id": sensor["FarmID"],
        "tower_group_id": sensor["TowerGroupID"],
        "tower_id": sensor["TowerID"],
        "device_id": sensor["DeviceID"],
        "sensor_id": sensor["SensorID"],
        "sensor_code": sensor["SensorCode"],
        "sensor_name": sensor["SensorName"],
        "measurement_parameter": measurement_parameter,
        "value": value,
        "unit": (
            sensor["MeasurementUnit"]
            or configuration["unit"]
        ),
        "timestamp": datetime.now(timezone.utc),
        "data_source": "simulator",
        "is_simulated": True,
        "scenario": scenario_name,
    }


def simulate_organisation_sensors(
    organisation_id: int,
    scenario_name: str = "normal",
) -> list[dict[str, Any]]:
    """
    Discover active sensors for an organisation and generate
    one simulated reading for each supported sensor.
    """

    # Validate scenario before accessing the database.
    get_scenario(scenario_name)

    sensors = discover_active_sensors(organisation_id)

    readings = []

    for sensor in sensors:
        reading = simulate_sensor_reading(
            sensor,
            scenario_name=scenario_name,
        )

        if reading is not None:
            readings.append(reading)

    return readings
