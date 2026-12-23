
from typing import Any, Optional

from app.repositories.base import BaseRepository


class DeviceCommandRepository(BaseRepository):
    """
    Database operations for MQTT device commands.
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
    # CREATE DEVICE COMMAND
    # --------------------------------------------------

    def create_command(
        self,
        command_data: dict[str, Any],
    ) -> Optional[dict]:

        query = """
            INSERT INTO dbo.DeviceCommands (
                OrganisationID,
                DeviceID,
                ActuatorID,
                RequestedByUserID,
                AutomationRuleID,
                CommandCode,
                IdempotencyKey,
                CorrelationID,
                CommandType,
                CommandPayload,
                MaximumRetries,
                ScheduledAt,
                ExpiresAt
            )
            OUTPUT INSERTED.*
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            );
        """

        params = (
            command_data["OrganisationID"],
            command_data["DeviceID"],
            command_data.get("ActuatorID"),
            command_data.get("RequestedByUserID"),
            command_data.get("AutomationRuleID"),
            command_data["CommandCode"],
            command_data["IdempotencyKey"],
            command_data.get("CorrelationID"),
            command_data["CommandType"],
            command_data["CommandPayload"],
            command_data.get("MaximumRetries", 3),
            command_data.get("ScheduledAt"),
            command_data.get("ExpiresAt"),
        )

        return self._fetch_one_and_commit(
            query,
            params,
        )

    # --------------------------------------------------
    # GET COMMAND BY ID
    # --------------------------------------------------

    def get_command_by_id(
        self,
        command_id: int,
        organisation_id: int,
    ) -> Optional[dict]:

        query = """
            SELECT *
            FROM dbo.DeviceCommands
            WHERE DeviceCommandID = ?
              AND OrganisationID = ?;
        """

        return self.fetch_one(
            query,
            (command_id, organisation_id),
        )

    # --------------------------------------------------
    # GET COMMAND BY IDEMPOTENCY KEY
    # --------------------------------------------------

    def get_command_by_idempotency_key(
        self,
        organisation_id: int,
        idempotency_key: str,
    ) -> Optional[dict]:

        query = """
            SELECT *
            FROM dbo.DeviceCommands
            WHERE OrganisationID = ?
              AND IdempotencyKey = ?;
        """

        return self.fetch_one(
            query,
            (organisation_id, idempotency_key),
        )

    # --------------------------------------------------
    # GET COMMAND BY COMMAND CODE
    # --------------------------------------------------

    def get_command_by_code(
        self,
        organisation_id: int,
        command_code: str,
    ) -> Optional[dict]:

        query = """
            SELECT *
            FROM dbo.DeviceCommands
            WHERE OrganisationID = ?
              AND CommandCode = ?;
        """

        return self.fetch_one(
            query,
            (organisation_id, command_code),
        )

    # --------------------------------------------------
    # GET ALL DEVICE COMMANDS
    # --------------------------------------------------

    def get_all_commands(
        self,
        organisation_id: int,
        device_id: Optional[int] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:

        query = """
            SELECT *
            FROM dbo.DeviceCommands
            WHERE OrganisationID = ?
        """

        params = [organisation_id]

        if device_id is not None:
            query += " AND DeviceID = ?"
            params.append(device_id)

        if status is not None:
            query += " AND Status = ?"
            params.append(status)

        query += """
            ORDER BY RequestedAt DESC
            OFFSET ? ROWS
            FETCH NEXT ? ROWS ONLY;
        """

        params.extend([offset, limit])

        return self.fetch_all(
            query,
            tuple(params),
        )

    # --------------------------------------------------
    # UPDATE COMMAND STATUS
    # --------------------------------------------------

    def update_command_status(
        self,
        command_id: int,
        organisation_id: int,
        status: str,
        device_response: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> Optional[dict]:

        query = """
            UPDATE dbo.DeviceCommands
            SET
                Status = ?,

                SentAt = CASE
                    WHEN ? = 'sent'
                    THEN SYSUTCDATETIME()
                    ELSE SentAt
                END,

                AcknowledgedAt = CASE
                    WHEN ? = 'acknowledged'
                    THEN SYSUTCDATETIME()
                    ELSE AcknowledgedAt
                END,

                CompletedAt = CASE
                    WHEN ? IN ('completed', 'failed', 'cancelled', 'expired')
                    THEN SYSUTCDATETIME()
                    ELSE CompletedAt
                END,

                DeviceResponse = COALESCE(?, DeviceResponse),
                ErrorMessage = ?,
                UpdatedAt = SYSUTCDATETIME()

            OUTPUT INSERTED.*

            WHERE DeviceCommandID = ?
              AND OrganisationID = ?;
        """

        params = (
            status,
            status,
            status,
            status,
            device_response,
            error_message,
            command_id,
            organisation_id,
        )

        return self._fetch_one_and_commit(
            query,
            params,
        )
