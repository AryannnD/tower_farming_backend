
from typing import Any, Optional

from app.repositories.base import BaseRepository


class DeviceRepository(BaseRepository):
    """Database operations for IoT devices."""

    # --------------------------------------------------
    # SHARED WRITE OPERATION
    # --------------------------------------------------

    def _fetch_one_and_commit(
        self,
        query: str,
        params: tuple = (),
    ) -> Optional[dict]:
        """
        Execute an INSERT or UPDATE query,
        fetch the returned record, and commit the transaction.
        """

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
    # CREATE DEVICE
    # --------------------------------------------------

    def create_device(
        self,
        device_data: dict[str, Any],
    ) -> Optional[dict]:

        query = """
            INSERT INTO dbo.Devices (
                OrganisationID,
                TowerGroupID,
                TowerID,
                DeviceName,
                DeviceCode,
                DeviceType,
                Manufacturer,
                ModelNumber,
                SerialNumber,
                FirmwareVersion,
                HardwareVersion,
                MACAddress,
                IPAddress,
                CommunicationProtocol,
                MQTTClientID,
                CredentialsSecretRef,
                Status,
                LastSeenAt,
                InstallationDate,
                IsActive
            )
            OUTPUT INSERTED.*
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            );
        """

        params = (
            device_data["OrganisationID"],
            device_data.get("TowerGroupID"),
            device_data.get("TowerID"),
            device_data["DeviceName"],
            device_data["DeviceCode"],
            device_data["DeviceType"],
            device_data.get("Manufacturer"),
            device_data.get("ModelNumber"),
            device_data.get("SerialNumber"),
            device_data.get("FirmwareVersion"),
            device_data.get("HardwareVersion"),
            device_data.get("MACAddress"),
            device_data.get("IPAddress"),
            device_data.get("CommunicationProtocol"),
            device_data.get("MQTTClientID"),
            device_data.get("CredentialsSecretRef"),
            device_data.get("Status", "planned"),
            device_data.get("LastSeenAt"),
            device_data.get("InstallationDate"),
            device_data.get("IsActive", True),
        )

        return self._fetch_one_and_commit(query, params)

    # --------------------------------------------------
    # GET DEVICE BY ID
    # --------------------------------------------------

    def get_device_by_id(
        self,
        device_id: int,
        organisation_id: int,
    ) -> Optional[dict]:

        query = """
            SELECT *
            FROM dbo.Devices
            WHERE DeviceID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        return self.fetch_one(
            query,
            (device_id, organisation_id),
        )

    # --------------------------------------------------
    # GET DEVICE BY CODE
    # --------------------------------------------------

    def get_device_by_code(
        self,
        organisation_id: int,
        device_code: str,
    ) -> Optional[dict]:

        query = """
            SELECT *
            FROM dbo.Devices
            WHERE OrganisationID = ?
              AND DeviceCode = ?;
        """

        return self.fetch_one(
            query,
            (organisation_id, device_code),
        )

    # --------------------------------------------------
    # GET DEVICE BY MQTT CLIENT ID
    # --------------------------------------------------

    def get_device_by_mqtt_client_id(
        self,
        mqtt_client_id: str,
    ) -> Optional[dict]:

        query = """
            SELECT *
            FROM dbo.Devices
            WHERE MQTTClientID = ?;
        """

        return self.fetch_one(
            query,
            (mqtt_client_id,),
        )

    # --------------------------------------------------
    # GET ALL DEVICES
    # --------------------------------------------------

    def get_all_devices(
        self,
        organisation_id: int,
        tower_id: Optional[int] = None,
        tower_group_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> list[dict]:

        query = """
            SELECT *
            FROM dbo.Devices
            WHERE OrganisationID = ?
              AND IsActive = 1
        """

        params = [organisation_id]

        if tower_id is not None:
            query += " AND TowerID = ?"
            params.append(tower_id)

        if tower_group_id is not None:
            query += " AND TowerGroupID = ?"
            params.append(tower_group_id)

        if status is not None:
            query += " AND Status = ?"
            params.append(status)

        query += " ORDER BY CreatedAt DESC;"

        return self.fetch_all(
            query,
            tuple(params),
        )

    # --------------------------------------------------
    # UPDATE DEVICE
    # --------------------------------------------------

    def update_device(
        self,
        device_id: int,
        organisation_id: int,
        device_data: dict[str, Any],
    ) -> Optional[dict]:

        allowed_fields = {
            "TowerGroupID",
            "TowerID",
            "DeviceName",
            "DeviceCode",
            "DeviceType",
            "Manufacturer",
            "ModelNumber",
            "SerialNumber",
            "FirmwareVersion",
            "HardwareVersion",
            "MACAddress",
            "IPAddress",
            "CommunicationProtocol",
            "MQTTClientID",
            "CredentialsSecretRef",
            "Status",
            "LastSeenAt",
            "InstallationDate",
        }

        fields = {
            key: value
            for key, value in device_data.items()
            if key in allowed_fields
        }

        if not fields:
            return self.get_device_by_id(
                device_id,
                organisation_id,
            )

        set_clause = ", ".join(
            f"{column} = ?" for column in fields
        )

        query = f"""
            UPDATE dbo.Devices
            SET {set_clause},
                UpdatedAt = SYSUTCDATETIME()
            OUTPUT INSERTED.*
            WHERE DeviceID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        params = tuple(fields.values()) + (
            device_id,
            organisation_id,
        )

        return self._fetch_one_and_commit(
            query,
            params,
        )

    # --------------------------------------------------
    # UPDATE DEVICE STATUS
    # --------------------------------------------------

    def update_device_status(
        self,
        device_id: int,
        organisation_id: int,
        status: str,
    ) -> Optional[dict]:

        query = """
            UPDATE dbo.Devices
            SET Status = ?,
                UpdatedAt = SYSUTCDATETIME()
            OUTPUT INSERTED.*
            WHERE DeviceID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        return self._fetch_one_and_commit(
            query,
            (status, device_id, organisation_id),
        )


    # --------------------------------------------------
    # UPDATE DEVICE LAST SEEN / HEARTBEAT
    # --------------------------------------------------

    def mark_device_online(
        self,
        device_id: int,
        organisation_id: int,
    ) -> Optional[dict]:
        """
        Mark an active device as online and update its
        last-seen timestamp using the SQL Server UTC clock.
        """

        query = """
            UPDATE dbo.Devices
            SET LastSeenAt = SYSUTCDATETIME(),
                Status = 'online',
                UpdatedAt = SYSUTCDATETIME()
            OUTPUT INSERTED.*
            WHERE DeviceID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        return self._fetch_one_and_commit(
            query,
            (device_id, organisation_id),
        )


    # --------------------------------------------------
    # MARK STALE DEVICES OFFLINE
    # --------------------------------------------------

    def mark_stale_devices_offline(
        self,
        timeout_minutes: int = 5,
    ) -> list[dict]:
        """
        Mark active online devices as offline when they
        have not sent telemetry within the configured timeout.

        Devices with no LastSeenAt timestamp are also marked
        offline if their current status is online.
        """

        if (
            isinstance(timeout_minutes, bool)
            or not isinstance(timeout_minutes, int)
            or timeout_minutes <= 0
        ):
            raise ValueError(
                "Timeout must be a positive integer."
            )

        query = """
            UPDATE dbo.Devices
            SET Status = 'offline',
                UpdatedAt = SYSUTCDATETIME()
            OUTPUT
                INSERTED.DeviceID,
                INSERTED.OrganisationID,
                INSERTED.DeviceName,
                INSERTED.Status,
                INSERTED.LastSeenAt
            WHERE IsActive = 1
              AND Status = 'online'
              AND (
                    LastSeenAt IS NULL
                    OR LastSeenAt < DATEADD(
                        MINUTE,
                        -?,
                        SYSUTCDATETIME()
                    )
              );
        """

        cursor = self.connection.cursor()

        try:
            cursor.execute(query, (timeout_minutes,))

            columns = [
                column[0]
                for column in cursor.description
            ]

            rows = cursor.fetchall()

            devices = [
                dict(zip(columns, row))
                for row in rows
            ]

            self.connection.commit()

            return devices

        except Exception:
            self.connection.rollback()
            raise

        finally:
            cursor.close()



    # --------------------------------------------------
    # DEACTIVATE DEVICE
    # --------------------------------------------------

    def deactivate_device(
        self,
        device_id: int,
        organisation_id: int,
    ) -> Optional[dict]:

        query = """
            UPDATE dbo.Devices
            SET IsActive = 0,
                UpdatedAt = SYSUTCDATETIME()
            OUTPUT INSERTED.*
            WHERE DeviceID = ?
              AND OrganisationID = ?
              AND IsActive = 1;
        """

        return self._fetch_one_and_commit(
            query,
            (device_id, organisation_id),
        )
