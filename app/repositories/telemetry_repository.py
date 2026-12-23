
from datetime import datetime
from typing import Any, Optional

from pymongo import ASCENDING, DESCENDING
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError


class TelemetryRepository:
    """
    Repository for storing and retrieving sensor telemetry
    from MongoDB.
    """

    COLLECTION_NAME = "telemetry_readings"

    def __init__(self, database: Database):
        self.database = database
        self.collection: Collection = database[self.COLLECTION_NAME]

    def create_indexes(self) -> None:
        """
        Create indexes to improve telemetry query performance
        and prevent duplicate MQTT messages.
        """

        self.collection.create_index(
            [
                ("organisation_id", ASCENDING),
                ("sensor_id", ASCENDING),
                ("timestamp", DESCENDING),
            ],
            name="idx_org_sensor_timestamp",
        )

        self.collection.create_index(
            [
                ("organisation_id", ASCENDING),
                ("device_id", ASCENDING),
                ("timestamp", DESCENDING),
            ],
            name="idx_org_device_timestamp",
        )

        self.collection.create_index(
            [
                ("organisation_id", ASCENDING),
                ("tower_group_id", ASCENDING),
                ("timestamp", DESCENDING),
            ],
            name="idx_org_tower_group_timestamp",
        )

        self.collection.create_index(
            [
                ("organisation_id", ASCENDING),
                ("tower_id", ASCENDING),
                ("timestamp", DESCENDING),
            ],
            name="idx_org_tower_timestamp",
        )

        self.collection.create_index(
            [
                ("organisation_id", ASCENDING),
                ("farm_id", ASCENDING),
                ("timestamp", DESCENDING),
            ],
            name="idx_org_farm_timestamp",
        )

        self.collection.create_index(
            [
                ("organisation_id", ASCENDING),
                ("timestamp", DESCENDING),
            ],
            name="idx_org_timestamp",
        )

        # Only documents with a string idempotency_key
        # are subject to this unique constraint.
        self.collection.create_index(
            [("idempotency_key", ASCENDING)],
            name="uq_telemetry_idempotency_key",
            unique=True,
            partialFilterExpression={
                "idempotency_key": {"$type": "string"}
            },
        )

    def insert_one(self, reading: dict[str, Any]) -> str:
        """
        Insert one telemetry reading.

        Returns the MongoDB document ID as a string.
        """

        result = self.collection.insert_one(reading)

        return str(result.inserted_id)

    def insert_one_if_new(
        self,
        reading: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Insert a telemetry reading only if its idempotency
        key has not already been stored.

        Returns whether the reading was inserted or identified
        as a duplicate.
        """

        if not reading.get("idempotency_key"):
            raise ValueError(
                "An idempotency key is required for this operation."
            )

        try:
            result = self.collection.insert_one(reading)

            return {
                "inserted": True,
                "duplicate": False,
                "inserted_id": str(result.inserted_id),
            }

        except DuplicateKeyError:
            return {
                "inserted": False,
                "duplicate": True,
                "inserted_id": None,
            }

    def insert_many(
        self,
        readings: list[dict[str, Any]],
    ) -> list[str]:
        """
        Insert multiple telemetry readings.

        Returns a list of MongoDB document IDs.
        """

        if not readings:
            return []

        result = self.collection.insert_many(
            readings,
            ordered=True,
        )

        return [
            str(document_id)
            for document_id in result.inserted_ids
        ]

    def get_readings(
        self,
        organisation_id: int,
        device_id: Optional[int] = None,
        sensor_id: Optional[int] = None,
        farm_id: Optional[int] = None,
        tower_group_id: Optional[int] = None,
        tower_id: Optional[int] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """
        Retrieve telemetry readings using optional filters.

        Results are sorted by timestamp, newest first.
        """

        query: dict[str, Any] = {
            "organisation_id": organisation_id,
        }

        if device_id is not None:
            query["device_id"] = device_id

        if sensor_id is not None:
            query["sensor_id"] = sensor_id

        if farm_id is not None:
            query["farm_id"] = farm_id

        if tower_group_id is not None:
            query["tower_group_id"] = tower_group_id

        if tower_id is not None:
            query["tower_id"] = tower_id

        timestamp_filter: dict[str, datetime] = {}

        if from_date is not None:
            timestamp_filter["$gte"] = from_date

        if to_date is not None:
            timestamp_filter["$lte"] = to_date

        if timestamp_filter:
            query["timestamp"] = timestamp_filter

        cursor = (
            self.collection.find(query)
            .sort("timestamp", DESCENDING)
            .limit(limit)
        )

        readings = []

        for reading in cursor:
            reading["_id"] = str(reading["_id"])
            readings.append(reading)

        return readings

    def count_readings(
        self,
        organisation_id: int,
        device_id: Optional[int] = None,
        sensor_id: Optional[int] = None,
        farm_id: Optional[int] = None,
        tower_group_id: Optional[int] = None,
        tower_id: Optional[int] = None,
    ) -> int:
        """
        Count telemetry readings using organisation,
        farm, tower group, tower, device and sensor filters.
        """

        query: dict[str, Any] = {
            "organisation_id": organisation_id,
        }

        if device_id is not None:
            query["device_id"] = device_id

        if sensor_id is not None:
            query["sensor_id"] = sensor_id

        if farm_id is not None:
            query["farm_id"] = farm_id

        if tower_group_id is not None:
            query["tower_group_id"] = tower_group_id

        if tower_id is not None:
            query["tower_id"] = tower_id

        return self.collection.count_documents(query)
