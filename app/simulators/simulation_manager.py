
import logging
import threading
from typing import Any

from app.services.telemetry_service import (
    generate_and_store_simulated_readings,
)

from app.simulators.scenarios import get_scenario


logger = logging.getLogger(__name__)

# 30 minutes = 1800 seconds
DEFAULT_SIMULATION_INTERVAL = 1800


class SimulationManager:
    """
    Manages continuous sensor simulation workers.

    Each organisation gets its own background thread.
    Each worker uses one selected environmental scenario.
    """

    def __init__(self):
        self._workers: dict[int, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def _simulation_worker(
        self,
        organisation_id: int,
        stop_event: threading.Event,
        interval: int,
        scenario_name: str,
    ) -> None:
        """
        Generate and store simulated telemetry continuously
        using the selected environmental scenario.
        """

        logger.info(
            "Simulation started for organisation %s using scenario %s",
            organisation_id,
            scenario_name,
        )

        try:
            # Generate the first batch immediately.
            while not stop_event.is_set():

                try:
                    result = generate_and_store_simulated_readings(
                        organisation_id=organisation_id,
                        scenario_name=scenario_name,
                    )

                    logger.info(
                        "Simulation result for organisation %s: %s",
                        organisation_id,
                        result,
                    )

                except Exception:
                    logger.exception(
                        "Simulation failed for organisation %s",
                        organisation_id,
                    )

                # Wait for the next cycle.
                # The event allows an immediate stop.
                if stop_event.wait(interval):
                    break

        finally:
            logger.info(
                "Simulation worker stopped for organisation %s",
                organisation_id,
            )

    def start_simulation(
        self,
        organisation_id: int,
        interval: int = DEFAULT_SIMULATION_INTERVAL,
        scenario_name: str = "normal",
    ) -> dict[str, Any]:
        """
        Start continuous simulation for an organisation
        using the selected scenario.
        """

        if organisation_id <= 0:
            raise ValueError(
                "Organisation ID must be greater than zero."
            )

        if interval < 1:
            raise ValueError(
                "Simulation interval must be greater than zero."
            )

        # Validate scenario before starting the worker.
        get_scenario(scenario_name)

        with self._lock:

            existing_worker = self._workers.get(organisation_id)

            if existing_worker is not None:
                if existing_worker["thread"].is_alive():
                    return {
                        "organisation_id": organisation_id,
                        "status": "already_running",
                        "scenario": existing_worker["scenario"],
                        "interval_seconds": existing_worker["interval"],
                        "message": "Simulation is already running.",
                    }

                # Remove a worker that has already terminated.
                self._workers.pop(organisation_id, None)

            stop_event = threading.Event()

            worker_thread = threading.Thread(
                target=self._simulation_worker,
                args=(
                    organisation_id,
                    stop_event,
                    interval,
                    scenario_name,
                ),
                name=f"sensor-simulation-org-{organisation_id}",
                daemon=True,
            )

            worker = {
                "thread": worker_thread,
                "stop_event": stop_event,
                "interval": interval,
                "scenario": scenario_name,
            }

            self._workers[organisation_id] = worker

            worker_thread.start()

        return {
            "organisation_id": organisation_id,
            "status": "started",
            "scenario": scenario_name,
            "interval_seconds": interval,
            "message": "Continuous sensor simulation started.",
        }

    def stop_simulation(
        self,
        organisation_id: int,
    ) -> dict[str, Any]:
        """
        Stop simulation for a particular organisation.
        """

        with self._lock:
            worker = self._workers.get(organisation_id)

            if worker is None:
                return {
                    "organisation_id": organisation_id,
                    "status": "not_running",
                    "message": "No simulation is running.",
                }

            worker["stop_event"].set()
            worker_thread = worker["thread"]

        # Wait for the worker to finish outside the lock.
        worker_thread.join(timeout=10)

        if worker_thread.is_alive():
            return {
                "organisation_id": organisation_id,
                "status": "stopping",
                "scenario": worker["scenario"],
                "message": "Simulation is still shutting down.",
            }

        with self._lock:
            current_worker = self._workers.get(organisation_id)

            if current_worker is worker:
                self._workers.pop(organisation_id, None)

        return {
            "organisation_id": organisation_id,
            "status": "stopped",
            "scenario": worker["scenario"],
            "message": "Continuous sensor simulation stopped.",
        }

    def get_simulation_status(
        self,
        organisation_id: int,
    ) -> dict[str, Any]:
        """
        Get simulation status for an organisation.
        """

        with self._lock:
            worker = self._workers.get(organisation_id)

            if worker is None:
                return {
                    "organisation_id": organisation_id,
                    "status": "stopped",
                }

            if not worker["thread"].is_alive():
                self._workers.pop(organisation_id, None)

                return {
                    "organisation_id": organisation_id,
                    "status": "stopped",
                }

            return {
                "organisation_id": organisation_id,
                "status": "running",
                "scenario": worker["scenario"],
                "interval_seconds": worker["interval"],
            }

    def stop_all(self) -> None:
        """
        Request shutdown of all running simulation workers.
        """

        with self._lock:
            workers = list(self._workers.items())

            for _, worker in workers:
                worker["stop_event"].set()

        for organisation_id, worker in workers:
            worker["thread"].join(timeout=10)

            logger.info(
                "Shutdown requested for organisation %s",
                organisation_id,
            )

        # Remove only workers that have actually terminated.
        with self._lock:
            for organisation_id, worker in workers:
                if not worker["thread"].is_alive():
                    if self._workers.get(organisation_id) is worker:
                        self._workers.pop(organisation_id, None)


# Shared simulation manager instance.
simulation_manager = SimulationManager()
