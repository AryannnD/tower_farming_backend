
import json
import logging
from typing import Any

from paho.mqtt.client import Client, MQTTMessage

from app.core.config import settings
from app.services.mqtt_telemetry_service import process_mqtt_telemetry
from app.services.device_command_service import (
    process_mqtt_command_response,
)


logger = logging.getLogger(__name__)

# MQTT subscription topics
TELEMETRY_TOPIC = "tower-farming/org/+/device/+/telemetry"

COMMAND_RESPONSE_TOPIC = (
    "tower-farming/org/+/device/+/command-response"
)


class MQTTSubscriber:
    def __init__(self, client: Client):
        self.client = client

        # Preserve the MQTT client's existing connection callback.
        self._previous_on_connect = self.client.on_connect

        # Register subscriber callbacks.
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def _on_connect(
        self,
        client: Client,
        userdata: Any,
        connect_flags: Any,
        reason_code: Any,
        properties: Any,
    ):
        # Run the original MQTT connection callback.
        if self._previous_on_connect:
            self._previous_on_connect(
                client,
                userdata,
                connect_flags,
                reason_code,
                properties,
            )

        # Subscribe only after a successful connection.
        if reason_code.is_failure:
            logger.error("MQTT connection failed. Subscription skipped.")
            return

        logger.info("MQTT subscriber connected to broker.")

        # Subscribe to sensor telemetry.
        self.subscribe(
            TELEMETRY_TOPIC,
            qos=settings.MQTT_QOS,
        )

        # Subscribe to device command responses.
        self.subscribe(
            COMMAND_RESPONSE_TOPIC,
            qos=settings.MQTT_QOS,
        )

    def subscribe(
        self,
        topic: str,
        qos: int | None = None,
    ) -> bool:

        if not self.client.is_connected():
            logger.warning(
                "Cannot subscribe: MQTT client is disconnected."
            )
            return False

        try:
            result, _ = self.client.subscribe(
                topic,
                qos=qos if qos is not None else 1,
            )

            if result != 0:
                logger.error(
                    "MQTT subscription failed for topic: %s",
                    topic,
                )
                return False

            logger.info(
                "Subscribed to MQTT topic: %s",
                topic,
            )
            return True

        except Exception:
            logger.exception(
                "Error while subscribing to MQTT topic."
            )
            return False

    def _on_message(
        self,
        client: Client,
        userdata: Any,
        message: MQTTMessage,
    ):
        try:
            payload_text = message.payload.decode("utf-8")
            payload = json.loads(payload_text)

            if not isinstance(payload, dict):
                raise ValueError(
                    "MQTT payload must be a JSON object."
                )

            result = self.process_message(
                message.topic,
                payload,
            )

            logger.info(
                "MQTT message processed successfully: %s",
                result,
            )

        except (
            UnicodeDecodeError,
            json.JSONDecodeError,
            ValueError,
        ) as exc:

            logger.warning(
                "Rejected MQTT message on topic '%s': %s",
                message.topic,
                exc,
            )

        except Exception:
            logger.exception(
                "Unexpected error processing MQTT message on topic '%s'.",
                message.topic,
            )

    def process_message(
        self,
        topic: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:

        # Route sensor telemetry messages.
        if topic.endswith("/telemetry"):
            return process_mqtt_telemetry(
                topic,
                payload,
            )

        # Route device command responses.
        if topic.endswith("/command-response"):
            return process_mqtt_command_response(
                topic,
                payload,
            )

        raise ValueError(
            "Unsupported MQTT topic."
        )
