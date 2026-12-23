
from typing import Any, Optional

from app.repositories.base import BaseRepository


class SensorRepository(BaseRepository):
    """Repository for Sensor database operations."""

    def _fetch_one_and_commit(
        self,
        query: str,
        params: tuple = (),
    ) -> Optional[dict[str, Any]]:

        cursor = self.connection.cursor()

        try:
            cursor.execute(query, params)

            row = cursor.fetchone()

            if row is None:
                self.connection.rollback()
                return None

            columns = [
                column[0]
                for column in cursor.description
            ]

            result = dict(zip(columns, row))

            self.connection.commit()

            return result

        except Exception:
            self.connection.rollback()
            raise

        finally:
            cursor.close()

    # --------------------------------------------------
    # CREATE SENSOR
    # --------------------------------------------------

    def create_sensor(
        self,
        sensor_data: dict[str, Any],
    ) -> dict[str, Any]:

        query = """
            INSERT INTO dbo.Sensors (
                OrganisationID,
                DeviceID,
                FarmID,
                TowerGroupID,
                TowerID,
                NutrientTankID,
                SensorName,
                SensorCode,
                SensorType,
                MeasurementParameter,
                MeasurementUnit,
                Manufacturer,
                ModelNumber,
                SerialNumber,
                CommunicationInterface,
                ModbusAddress,
                RegisterConfiguration,
                CalibrationDate,
                NextCalibrationDate,
                InstallationDate,
                Status
            )
            OUTPUT INSERTED.*
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            );
        """

        params = (
            sensor_data["OrganisationID"],
            sensor_data["DeviceID"],
            sensor_data.get("FarmID"),
            sensor_data.get("TowerGroupID"),
            sensor_data.get("TowerID"),
            sensor_data.get("NutrientTankID"),
            sensor_data["SensorName"],
            sensor_data["SensorCode"],
            sensor_data["SensorType"],
            sensor_data["MeasurementParameter"],
            sensor_data.get("MeasurementUnit"),
            sensor_data.get("Manufacturer"),
            sensor_data.get("ModelNumber"),
            sensor_data.get("SerialNumber"),
            sensor_data.get("CommunicationInterface"),
            sensor_data.get("ModbusAddress"),
            sensor_data.get("RegisterConfiguration"),
            sensor_data.get("CalibrationDate"),
            sensor_data.get("NextCalibrationDate"),
            sensor_data.get("InstallationDate"),
            sensor_data.get("Status", "active"),
        )

        result = self._fetch_one_and_commit(
            query,
            params,
        )

        if result is None:
            raise RuntimeError("Sensor creation failed.")

        return result

    # --------------------------------------------------
    # GET SENSOR BY ID
    # --------------------------------------------------

    def get_sensor_by_id(
        self,
        sensor_id: int,
        organisation_id: int,
    ) -> Optional[dict[str, Any]]:

        query = """
            SELECT *
            FROM dbo.Sensors
            WHERE SensorID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        return self.fetch_one(
            query,
            (sensor_id, organisation_id),
        )

    # --------------------------------------------------
    # GET SENSOR BY CODE
    # --------------------------------------------------

    def get_sensor_by_code(
        self,
        organisation_id: int,
        sensor_code: str,
    ) -> Optional[dict[str, Any]]:

        query = """
            SELECT *
            FROM dbo.Sensors
            WHERE OrganisationID = ?
              AND SensorCode = ?;
        """

        return self.fetch_one(
            query,
            (organisation_id, sensor_code),
        )

    # --------------------------------------------------
    # GET ALL SENSORS
    # --------------------------------------------------

    def get_all_sensors(
        self,
        organisation_id: int,
        device_id: Optional[int] = None,
        farm_id: Optional[int] = None,
        tower_group_id: Optional[int] = None,
        tower_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> list[dict[str, Any]]:

        query = """
            SELECT *
            FROM dbo.Sensors
            WHERE OrganisationID = ?
              AND IsActive = 1
        """

        params = [organisation_id]

        if device_id is not None:
            query += " AND DeviceID = ?"
            params.append(device_id)

        if farm_id is not None:
            query += " AND FarmID = ?"
            params.append(farm_id)

        if tower_group_id is not None:
            query += " AND TowerGroupID = ?"
            params.append(tower_group_id)

        if tower_id is not None:
            query += " AND TowerID = ?"
            params.append(tower_id)

        if status is not None:
            query += " AND Status = ?"
            params.append(status)

        query += " ORDER BY SensorID DESC"

        return self.fetch_all(
            query,
            tuple(params),
        )

    # --------------------------------------------------
    # UPDATE SENSOR
    # --------------------------------------------------

    def update_sensor(
        self,
        sensor_id: int,
        organisation_id: int,
        sensor_data: dict[str, Any],
    ) -> Optional[dict[str, Any]]:

        allowed_columns = {
            "DeviceID",
            "FarmID",
            "TowerGroupID",
            "TowerID",
            "NutrientTankID",
            "SensorName",
            "SensorCode",
            "SensorType",
            "MeasurementParameter",
            "MeasurementUnit",
            "Manufacturer",
            "ModelNumber",
            "SerialNumber",
            "CommunicationInterface",
            "ModbusAddress",
            "RegisterConfiguration",
            "CalibrationDate",
            "NextCalibrationDate",
            "InstallationDate",
        }

        updates = {
            key: value
            for key, value in sensor_data.items()
            if key in allowed_columns
        }

        if not updates:
            return self.get_sensor_by_id(
                sensor_id,
                organisation_id,
            )

        set_clause = ", ".join(
            f"{column} = ?"
            for column in updates
        )

        query = f"""
            UPDATE dbo.Sensors
            SET {set_clause},
                UpdatedAt = SYSUTCDATETIME()
            OUTPUT INSERTED.*
            WHERE SensorID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        params = (
            *updates.values(),
            sensor_id,
            organisation_id,
        )

        return self._fetch_one_and_commit(
            query,
            params,
        )

    # --------------------------------------------------
    # UPDATE SENSOR STATUS
    # --------------------------------------------------

    def update_sensor_status(
        self,
        sensor_id: int,
        organisation_id: int,
        status: str,
    ) -> Optional[dict[str, Any]]:

        query = """
            UPDATE dbo.Sensors
            SET Status = ?,
                UpdatedAt = SYSUTCDATETIME()
            OUTPUT INSERTED.*
            WHERE SensorID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        return self._fetch_one_and_commit(
            query,
            (
                status,
                sensor_id,
                organisation_id,
            ),
        )

    # --------------------------------------------------
    # DEACTIVATE SENSOR
    # --------------------------------------------------

    def deactivate_sensor(
        self,
        sensor_id: int,
        organisation_id: int,
    ) -> Optional[dict[str, Any]]:

        query = """
            UPDATE dbo.Sensors
            SET IsActive = 0,
                UpdatedAt = SYSUTCDATETIME()
            OUTPUT INSERTED.*
            WHERE SensorID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        return self._fetch_one_and_commit(
            query,
            (
                sensor_id,
                organisation_id,
            ),
        )
