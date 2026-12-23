
# app/integrations/mqtt/client.py

import logging
from typing import Optional

import paho.mqtt.client as mqtt

from app.core.config import settings


logger = logging.getLogger(__name__)


class MQTTClient:
    """Manages the MQTT broker connection for Tower Farming."""

    def __init__(self):
        self.client: Optional[mqtt.Client] = None
        self._started = False

        if not settings.MQTT_ENABLED:
            logger.info("MQTT integration is disabled.")
            return

        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=settings.MQTT_CLIENT_ID,
            protocol=mqtt.MQTTv311,
        )

        # Configure broker authentication when credentials are provided.
        if settings.MQTT_USERNAME and settings.MQTT_PASSWORD:
            self.client.username_pw_set(
                settings.MQTT_USERNAME,
                settings.MQTT_PASSWORD,
            )

        # Automatically retry connections after disconnection.
        self.client.reconnect_delay_set(
            min_delay=1,
            max_delay=30,
        )

        # MQTT connection callback.
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect

    def _on_connect(
        self,
        client,
        userdata,
        connect_flags,
        reason_code,
        properties,
    ):
        if reason_code.is_failure:
            logger.error(
                "MQTT connection failed: %s",
                reason_code,
            )
        else:
            logger.info(
                "Connected to MQTT broker at %s:%s",
                settings.MQTT_BROKER_HOST,
                settings.MQTT_BROKER_PORT,
            )

    def _on_disconnect(
        self,
        client,
        userdata,
        disconnect_flags,
        reason_code,
        properties,
    ):
        logger.warning(
            "Disconnected from MQTT broker. Reason: %s",
            reason_code,
        )

    def start(self) -> bool:
        """Start the MQTT network loop and connect asynchronously."""

        if not settings.MQTT_ENABLED:
            logger.info("MQTT is disabled. Skipping connection.")
            return False

        if self.client is None:
            logger.error("MQTT client has not been initialized.")
            return False

        if self._started:
            logger.info("MQTT client is already running.")
            return True

        try:
            self.client.connect_async(
                host=settings.MQTT_BROKER_HOST,
                port=settings.MQTT_BROKER_PORT,
                keepalive=settings.MQTT_KEEPALIVE,
            )

            self.client.loop_start()
            self._started = True

            logger.info("MQTT client network loop started.")
            return True

        except Exception:
            logger.exception("Failed to start MQTT client.")
            return False

    def stop(self) -> None:
        """Disconnect from the broker and stop the network loop."""

        if self.client is None or not self._started:
            return

        try:
            self.client.disconnect()
            self.client.loop_stop()
            self._started = False

            logger.info("MQTT client stopped.")

        except Exception:
            logger.exception("Error while stopping MQTT client.")


# Shared MQTT client instance
mqtt_client = MQTTClient()
