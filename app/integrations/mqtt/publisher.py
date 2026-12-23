
# app/integrations/mqtt/publisher.py

import json
import logging
from typing import Any

import paho.mqtt.client as mqtt

from app.core.config import settings


logger = logging.getLogger(__name__)


class MQTTPublisher:
    """Publishes commands and messages to IoT devices."""

    def __init__(self, mqtt_client: mqtt.Client):
        self.client = mqtt_client

    def publish(
        self,
        topic: str,
        payload: dict[str, Any],
        qos: int | None = None,
        retain: bool = False,
    ) -> bool:
        """
        Publish a JSON message to an MQTT topic.

        Args:
            topic: Destination MQTT topic.
            payload: JSON-serializable message.
            qos: MQTT delivery quality (defaults to configured QoS).
            retain: Whether the broker should retain the message.

        Returns:
            True if the broker accepted the message for publishing.
        """

        if not self.client.is_connected():
            logger.warning(
                "Cannot publish: MQTT client is not connected."
            )
            return False

        if not topic or not isinstance(topic, str):
            logger.error("Invalid MQTT topic.")
            return False

        if not isinstance(payload, dict):
            logger.error("MQTT payload must be a dictionary.")
            return False

        try:
            selected_qos = settings.MQTT_QOS if qos is None else qos

            if selected_qos not in (0, 1, 2):
                logger.error("Invalid MQTT QoS: %s", selected_qos)
                return False

            message = json.dumps(payload)

            result = self.client.publish(
                topic=topic,
                payload=message,
                qos=selected_qos,
                retain=retain,
            )

            if result.rc != mqtt.MQTT_ERR_SUCCESS:
                logger.error(
                    "Failed to publish MQTT message. Topic: %s, Error: %s",
                    topic,
                    result.rc,
                )
                return False

            logger.info(
                "MQTT message queued for publishing. Topic: %s",
                topic,
            )

            return True

        except (TypeError, ValueError):
            logger.exception("MQTT payload is not JSON serializable.")
            return False

        except Exception:
            logger.exception(
                "Unexpected error publishing MQTT message."
            )
            return False
