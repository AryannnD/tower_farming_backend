
from typing import Any, Optional

from app.repositories.base import BaseRepository


class ActuatorRepository(BaseRepository):
    """
    Database operations for actuator management.
    """

    # --------------------------------------------------
    # SHARED WRITE OPERATION
    # --------------------------------------------------

    def _fetch_one_and_commit(
        self,
        query: str,
        params: tuple = (),
    ) -> Optional[dict]:

        cursor = self.connection.cursor()

        try:
            cursor.execute(query, params)

            row = cursor.fetchone()
            result = None

            if row is not None:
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
    # CREATE ACTUATOR
    # --------------------------------------------------

    def create_actuator(
        self,
        actuator_data: dict[str, Any],
    ) -> Optional[dict]:

        query = """
            INSERT INTO dbo.Actuators (
                OrganisationID,
                DeviceID,
                FarmID,
                TowerGroupID,
                TowerID,
                ActuatorName,
                ActuatorCode,
                ActuatorType,
                Manufacturer,
                ModelNumber,
                SerialNumber,
                ControlInterface,
                CommunicationProtocol,
                RatedVoltage,
                RatedPower,
                PowerUnit,
                MinimumOperatingValue,
                MaximumOperatingValue,
                Status,
                InstallationDate
            )
            OUTPUT INSERTED.*
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            );
        """

        params = (
            actuator_data["OrganisationID"],
            actuator_data["DeviceID"],
            actuator_data.get("FarmID"),
            actuator_data.get("TowerGroupID"),
            actuator_data.get("TowerID"),
            actuator_data["ActuatorName"],
            actuator_data["ActuatorCode"],
            actuator_data["ActuatorType"],
            actuator_data.get("Manufacturer"),
            actuator_data.get("ModelNumber"),
            actuator_data.get("SerialNumber"),
            actuator_data.get("ControlInterface"),
            actuator_data.get("CommunicationProtocol"),
            actuator_data.get("RatedVoltage"),
            actuator_data.get("RatedPower"),
            actuator_data.get("PowerUnit"),
            actuator_data.get("MinimumOperatingValue"),
            actuator_data.get("MaximumOperatingValue"),
            actuator_data.get("Status", "inactive"),
            actuator_data.get("InstallationDate"),
        )

        return self._fetch_one_and_commit(
            query,
            params,
        )

    # --------------------------------------------------
    # GET ACTUATOR BY ID
    # --------------------------------------------------

    def get_actuator_by_id(
        self,
        actuator_id: int,
        organisation_id: int,
        include_inactive: bool = False,
    ) -> Optional[dict]:

        query = """
            SELECT *
            FROM dbo.Actuators
            WHERE ActuatorID = ?
              AND OrganisationID = ?
        """

        params = [
            actuator_id,
            organisation_id,
        ]

        if not include_inactive:
            query += " AND IsActive = 1"

        query += ";"

        return self.fetch_one(
            query,
            tuple(params),
        )

    # --------------------------------------------------
    # GET ACTUATOR BY CODE
    # --------------------------------------------------

    def get_actuator_by_code(
        self,
        organisation_id: int,
        actuator_code: str,
    ) -> Optional[dict]:

        query = """
            SELECT *
            FROM dbo.Actuators
            WHERE OrganisationID = ?
              AND ActuatorCode = ?;
        """

        return self.fetch_one(
            query,
            (
                organisation_id,
                actuator_code,
            ),
        )

    # --------------------------------------------------
    # GET ALL ACTUATORS
    # --------------------------------------------------

    def get_all_actuators(
        self,
        organisation_id: int,
        device_id: Optional[int] = None,
        farm_id: Optional[int] = None,
        tower_group_id: Optional[int] = None,
        tower_id: Optional[int] = None,
        actuator_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:

        query = """
            SELECT *
            FROM dbo.Actuators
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

        if actuator_type is not None:
            query += " AND ActuatorType = ?"
            params.append(actuator_type)

        if status is not None:
            query += " AND Status = ?"
            params.append(status)

        query += """
            ORDER BY CreatedAt DESC
            OFFSET ? ROWS
            FETCH NEXT ? ROWS ONLY;
        """

        params.extend([
            offset,
            limit,
        ])

        return self.fetch_all(
            query,
            tuple(params),
        )

    # --------------------------------------------------
    # UPDATE ACTUATOR DETAILS
    # --------------------------------------------------

    def update_actuator(
        self,
        actuator_id: int,
        organisation_id: int,
        update_data: dict[str, Any],
    ) -> Optional[dict]:

        allowed_columns = {
            "DeviceID",
            "FarmID",
            "TowerGroupID",
            "TowerID",
            "ActuatorName",
            "ActuatorCode",
            "ActuatorType",
            "Manufacturer",
            "ModelNumber",
            "SerialNumber",
            "ControlInterface",
            "CommunicationProtocol",
            "RatedVoltage",
            "RatedPower",
            "PowerUnit",
            "MinimumOperatingValue",
            "MaximumOperatingValue",
            "InstallationDate",
        }

        update_fields = {
            key: value
            for key, value in update_data.items()
            if key in allowed_columns
        }

        if not update_fields:
            return self.get_actuator_by_id(
                actuator_id,
                organisation_id,
            )

        set_clauses = [
            f"{column} = ?"
            for column in update_fields
        ]

        params = list(update_fields.values())

        set_clauses.append(
            "UpdatedAt = SYSUTCDATETIME()"
        )

        query = f"""
            UPDATE dbo.Actuators
            SET {", ".join(set_clauses)}
            OUTPUT INSERTED.*
            WHERE ActuatorID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        params.extend([
            actuator_id,
            organisation_id,
        ])

        return self._fetch_one_and_commit(
            query,
            tuple(params),
        )

    # --------------------------------------------------
    # UPDATE ACTUATOR STATUS
    # --------------------------------------------------

    def update_actuator_status(
        self,
        actuator_id: int,
        organisation_id: int,
        status: str,
    ) -> Optional[dict]:

        query = """
            UPDATE dbo.Actuators
            SET
                Status = ?,

                LastActivatedAt = CASE
                    WHEN ? = 'operating'
                    THEN SYSUTCDATETIME()
                    ELSE LastActivatedAt
                END,

                UpdatedAt = SYSUTCDATETIME()

            OUTPUT INSERTED.*

            WHERE ActuatorID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        params = (
            status,
            status,
            actuator_id,
            organisation_id,
        )

        return self._fetch_one_and_commit(
            query,
            params,
        )

    # --------------------------------------------------
    # DEACTIVATE ACTUATOR
    # --------------------------------------------------

    def deactivate_actuator(
        self,
        actuator_id: int,
        organisation_id: int,
    ) -> Optional[dict]:

        query = """
            UPDATE dbo.Actuators
            SET
                IsActive = 0,
                Status = 'inactive',
                UpdatedAt = SYSUTCDATETIME()

            OUTPUT INSERTED.*

            WHERE ActuatorID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        params = (
            actuator_id,
            organisation_id,
        )

        return self._fetch_one_and_commit(
            query,
            params,
        )
