
import logging
import time
from threading import Event, Thread

from app.core.config import settings
from app.db.sql_server import get_sql_server_connection
from app.repositories.device_repository import DeviceRepository


logger = logging.getLogger(__name__)


class DeviceMonitorService:
    """
    Background service that detects devices which have
    stopped sending telemetry.
    """

    def __init__(
        self,
        timeout_minutes: int = 5,
        check_interval_seconds: int = 60,
    ):
        if timeout_minutes <= 0:
            raise ValueError("Timeout must be positive.")

        if check_interval_seconds <= 0:
            raise ValueError("Check interval must be positive.")

        self.timeout_minutes = timeout_minutes
        self.check_interval_seconds = check_interval_seconds

        self._stop_event = Event()
        self._thread: Thread | None = None

    def check_devices(self) -> list[dict]:
        """
        Perform one offline-detection check.

        Creates a separate SQL connection for this operation.
        """

        connection = None

        try:
            connection = get_sql_server_connection()

            repository = DeviceRepository(connection)

            offline_devices = repository.mark_stale_devices_offline(
                timeout_minutes=self.timeout_minutes,
            )

            for device in offline_devices:
                logger.warning(
                    "Device marked offline. "
                    "Organisation: %s, Device: %s, Name: %s, "
                    "Last seen: %s",
                    device["OrganisationID"],
                    device["DeviceID"],
                    device["DeviceName"],
                    device["LastSeenAt"],
                )

            if offline_devices:
                logger.info(
                    "%s device(s) marked offline.",
                    len(offline_devices),
                )

            return offline_devices

        except Exception:
            logger.exception("Device offline detection check failed.")
            return []

        finally:
            if connection is not None:
                connection.close()

    def _monitor_loop(self):
        """
        Execute offline detection periodically.
        """

        logger.info(
            "Device monitor started. Timeout: %s minutes, "
            "Check interval: %s seconds.",
            self.timeout_minutes,
            self.check_interval_seconds,
        )

        while not self._stop_event.is_set():
            self.check_devices()

            self._stop_event.wait(
                self.check_interval_seconds
            )

        logger.info("Device monitor stopped.")

    def start(self):
        """
        Start the background monitoring thread.
        """

        if self._thread and self._thread.is_alive():
            logger.warning("Device monitor is already running.")
            return

        self._stop_event.clear()

        self._thread = Thread(
            target=self._monitor_loop,
            name="device-offline-monitor",
            daemon=True,
        )

        self._thread.start()

    def stop(self):
        """
        Stop the background monitoring thread.
        """

        self._stop_event.set()

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=10)

        self._thread = None


# Shared device monitoring service.
device_monitor = DeviceMonitorService(
    timeout_minutes=5,
    check_interval_seconds=60,
)
