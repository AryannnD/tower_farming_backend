
import json
import logging
from typing import Any, Optional
from uuid import uuid4

from app.repositories.device_repository import DeviceRepository
from app.repositories.device_command_repository import (
    DeviceCommandRepository,
)
from app.services.device_service import validate_organisation
from app.integrations.mqtt.publisher import MQTTPublisher
from app.integrations.mqtt.client import mqtt_client
from app.db.sql_server import get_sql_server_connection


logger = logging.getLogger(__name__)


# --------------------------------------------------
# CUSTOM EXCEPTIONS
# --------------------------------------------------

class CommandDeviceNotFoundError(Exception):
    pass


class DeviceOfflineError(Exception):
    pass


class CommandCodeAlreadyExistsError(Exception):
    pass


class IdempotencyKeyAlreadyExistsError(Exception):
    pass


class DeviceCommandNotFoundError(Exception):
    pass


class MQTTCommandPublishError(Exception):
    pass


# --------------------------------------------------
# CREATE DEVICE COMMAND
# --------------------------------------------------

def create_device_command(
    organisation_id: int,
    device_id: int,
    command_data: dict[str, Any],
    connection,
    requested_by_user_id: Optional[int] = None,
) -> dict[str, Any]:
    """
    Validate, save and publish an MQTT device command.

    The command is first stored in SQL Server with its
    default pending status.

    After successful MQTT publishing, its status becomes sent.
    """

    # ----------------------------------------------
    # VALIDATE ORGANISATION
    # ----------------------------------------------

    validate_organisation(
        organisation_id,
        connection,
    )

    # ----------------------------------------------
    # VALIDATE DEVICE
    # ----------------------------------------------

    device_repository = DeviceRepository(connection)

    device = device_repository.get_device_by_id(
        device_id,
        organisation_id,
    )

    if not device:
        raise CommandDeviceNotFoundError(
            "Device not found in this organisation."
        )

    if device["Status"] != "online":
        raise DeviceOfflineError(
            "Device is currently offline. "
            "Only online devices can receive immediate commands."
        )

    # ----------------------------------------------
    # VALIDATE COMMAND INPUT
    # ----------------------------------------------

    command_code = command_data["CommandCode"].strip()
    command_type = command_data["CommandType"].strip()
    idempotency_key = command_data["IdempotencyKey"].strip()

    if not command_code:
        raise ValueError("Command code cannot be empty.")

    if not command_type:
        raise ValueError("Command type cannot be empty.")

    if not idempotency_key:
        raise ValueError("Idempotency key cannot be empty.")

    command_payload = command_data["CommandPayload"]

    if not isinstance(command_payload, dict):
        raise ValueError(
            "CommandPayload must be a JSON object."
        )

    # ----------------------------------------------
    # INITIALISE COMMAND REPOSITORY
    # ----------------------------------------------

    command_repository = DeviceCommandRepository(connection)

    # ----------------------------------------------
    # CHECK IDEMPOTENCY KEY
    # ----------------------------------------------

    existing_command = (
        command_repository.get_command_by_idempotency_key(
            organisation_id,
            idempotency_key,
        )
    )

    if existing_command:
        return {
            "message": "This command request was already submitted.",
            "duplicate": True,
            "command": existing_command,
        }

    # ----------------------------------------------
    # CHECK COMMAND CODE
    # ----------------------------------------------

    existing_code = command_repository.get_command_by_code(
        organisation_id,
        command_code,
    )

    if existing_code:
        raise CommandCodeAlreadyExistsError(
            "This command code already exists in this organisation."
        )

    # ----------------------------------------------
    # GENERATE CORRELATION ID
    # ----------------------------------------------

    correlation_id = command_data.get("CorrelationID")

    if correlation_id is not None:
        correlation_id = correlation_id.strip()

    if not correlation_id:
        correlation_id = str(uuid4())

    # ----------------------------------------------
    # PREPARE DATABASE RECORD
    # ----------------------------------------------

    command_record = {
        "OrganisationID": organisation_id,
        "DeviceID": device_id,
        "ActuatorID": command_data.get("ActuatorID"),
        "RequestedByUserID": requested_by_user_id,
        "AutomationRuleID": command_data.get("AutomationRuleID"),
        "CommandCode": command_code,
        "IdempotencyKey": idempotency_key,
        "CorrelationID": correlation_id,
        "CommandType": command_type,
        "CommandPayload": json.dumps(command_payload),
        "MaximumRetries": command_data.get("MaximumRetries", 3),
        "ScheduledAt": command_data.get("ScheduledAt"),
        "ExpiresAt": command_data.get("ExpiresAt"),
    }

    # ----------------------------------------------
    # SAVE COMMAND IN SQL SERVER
    # ----------------------------------------------

    created_command = command_repository.create_command(
        command_record
    )

    if not created_command:
        raise RuntimeError(
            "Device command could not be created."
        )

    # ----------------------------------------------
    # PREPARE MQTT TOPIC AND MESSAGE
    # ----------------------------------------------

    mqtt_topic = (
        f"tower-farming/org/{organisation_id}"
        f"/device/{device_id}/commands"
    )

    mqtt_message = {
        "command_id": created_command["DeviceCommandID"],
        "command_code": command_code,
        "correlation_id": correlation_id,
        "command_type": command_type,
        "payload": command_payload,
    }

    # ----------------------------------------------
    # PUBLISH MQTT COMMAND
    # ----------------------------------------------

    publisher = MQTTPublisher(mqtt_client.client)

    try:
        published = publisher.publish(
            topic=mqtt_topic,
            payload=mqtt_message,
        )

    except Exception as exc:
        logger.exception(
            "Unexpected MQTT publishing error for command %s",
            created_command["DeviceCommandID"],
        )

        return {
            "message": (
                "Command saved but MQTT publishing failed. "
                "Command remains pending."
            ),
            "duplicate": False,
            "published": False,
            "command": created_command,
            "error": str(exc),
        }

    if not published:
        return {
            "message": (
                "Command saved but MQTT publishing was unsuccessful. "
                "Command remains pending."
            ),
            "duplicate": False,
            "published": False,
            "command": created_command,
        }

    # ----------------------------------------------
    # UPDATE COMMAND STATUS TO SENT
    # ----------------------------------------------

    updated_command = command_repository.update_command_status(
        command_id=created_command["DeviceCommandID"],
        organisation_id=organisation_id,
        status="sent",
    )

    if not updated_command:
        raise RuntimeError(
            "MQTT publishing succeeded, but command status "
            "could not be updated."
        )

    return {
        "message": "Device command published successfully.",
        "duplicate": False,
        "published": True,
        "command": updated_command,
    }


# --------------------------------------------------
# GET DEVICE COMMAND
# --------------------------------------------------

def get_device_command(
    command_id: int,
    organisation_id: int,
    connection,
) -> dict[str, Any]:

    validate_organisation(
        organisation_id,
        connection,
    )

    repository = DeviceCommandRepository(connection)

    command = repository.get_command_by_id(
        command_id,
        organisation_id,
    )

    if not command:
        raise DeviceCommandNotFoundError(
            "Device command not found in this organisation."
        )

    return command


# --------------------------------------------------
# GET ALL DEVICE COMMANDS
# --------------------------------------------------

def get_device_commands(
    organisation_id: int,
    connection,
    device_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:

    validate_organisation(
        organisation_id,
        connection,
    )

    if limit < 1 or limit > 100:
        raise ValueError(
            "Limit must be between 1 and 100."
        )

    if offset < 0:
        raise ValueError(
            "Offset cannot be negative."
        )

    allowed_statuses = {
        "pending",
        "sent",
        "acknowledged",
        "completed",
        "failed",
        "expired",
        "cancelled",
    }

    if status is not None and status not in allowed_statuses:
        raise ValueError("Invalid command status.")

    repository = DeviceCommandRepository(connection)

    return repository.get_all_commands(
        organisation_id=organisation_id,
        device_id=device_id,
        status=status,
        limit=limit,
        offset=offset,
    )


# --------------------------------------------------
# PROCESS MQTT DEVICE COMMAND RESPONSE
# --------------------------------------------------

def process_mqtt_command_response(
    topic: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """
    Process an MQTT command response received from a device.

    Expected topic:
    tower-farming/org/{organisation_id}/device/{device_id}/command-response
    """

    connection = None

    try:
        # ------------------------------------------
        # VALIDATE MQTT TOPIC
        # ------------------------------------------

        topic_parts = topic.split("/")

        if (
            len(topic_parts) != 6
            or topic_parts[0] != "tower-farming"
            or topic_parts[1] != "org"
            or topic_parts[3] != "device"
            or topic_parts[5] != "command-response"
        ):
            raise ValueError("Invalid command-response MQTT topic.")

        try:
            organisation_id = int(topic_parts[2])
            device_id = int(topic_parts[4])
        except ValueError:
            raise ValueError("Invalid organisation or device ID in MQTT topic.")

        if organisation_id <= 0 or device_id <= 0:
            raise ValueError("Organisation ID and Device ID must be positive.")

        # ------------------------------------------
        # VALIDATE PAYLOAD
        # ------------------------------------------

        command_id = payload.get("command_id")
        correlation_id = payload.get("correlation_id")
        status = payload.get("status")

        if (
            not isinstance(command_id, int)
            or isinstance(command_id, bool)
            or command_id <= 0
        ):
            raise ValueError("Valid command_id is required.")

        if not isinstance(correlation_id, str) or not correlation_id.strip():
            raise ValueError("Valid correlation_id is required.")

        if not isinstance(status, str):
            raise ValueError("Command response status is required.")

        status = status.strip().lower()

        allowed_statuses = {
            "acknowledged",
            "completed",
            "failed",
        }

        if status not in allowed_statuses:
            raise ValueError("Unsupported command response status.")

        device_response = payload.get("device_response", {})

        if not isinstance(device_response, dict):
            raise ValueError("device_response must be a JSON object.")

        error_message = payload.get("error_message")

        if error_message is not None:
            if not isinstance(error_message, str):
                raise ValueError("error_message must be a string.")

            error_message = error_message.strip() or None

        if status == "failed" and not error_message:
            error_message = "Device reported command execution failure."

        # ------------------------------------------
        # CONNECT TO SQL SERVER
        # ------------------------------------------

        connection = get_sql_server_connection()

        repository = DeviceCommandRepository(connection)

        # ------------------------------------------
        # FETCH COMMAND
        # ------------------------------------------

        command = repository.get_command_by_id(
            command_id=command_id,
            organisation_id=organisation_id,
        )

        if not command:
            raise DeviceCommandNotFoundError(
                "Command not found in this organisation."
            )

        # ------------------------------------------
        # VERIFY DEVICE OWNERSHIP
        # ------------------------------------------

        if command["DeviceID"] != device_id:
            raise ValueError(
                "Command does not belong to the responding device."
            )

        # ------------------------------------------
        # VERIFY CORRELATION ID
        # ------------------------------------------

        if command["CorrelationID"] != correlation_id:
            raise ValueError(
                "Correlation ID does not match the original command."
            )

        # ------------------------------------------
        # VALIDATE STATUS TRANSITION
        # ------------------------------------------

        current_status = command["Status"]

        allowed_transitions = {
            "sent": {
                "acknowledged",
                "completed",
                "failed",
            },
            "acknowledged": {
                "completed",
                "failed",
            },
        }

        # ------------------------------------------
        # HANDLE DUPLICATE RESPONSE
        # ------------------------------------------

        if current_status == status:
            return {
                "message": "Duplicate command response ignored.",
                "duplicate": True,
                "command_id": command_id,
                "status": current_status,
            }

        if status not in allowed_transitions.get(current_status, set()):
            raise ValueError(
                f"Invalid command status transition: "
                f"{current_status} -> {status}."
            )

        # ------------------------------------------
        # UPDATE COMMAND IN SQL SERVER
        # ------------------------------------------

        updated_command = repository.update_command_status(
            command_id=command_id,
            organisation_id=organisation_id,
            status=status,
            device_response=json.dumps(device_response),
            error_message=error_message,
        )

        if not updated_command:
            raise DeviceCommandNotFoundError(
                "Command could not be updated."
            )

        logger.info(
            "Device command %s updated to status '%s'.",
            command_id,
            status,
        )

        return {
            "message": "Device command response processed successfully.",
            "duplicate": False,
            "command_id": command_id,
            "device_id": device_id,
            "status": updated_command["Status"],
        }

    except Exception:
        logger.exception(
            "Failed to process MQTT command response. Topic: %s",
            topic,
        )
        raise

    finally:
        if connection is not None:
            connection.close()
