
from typing import Any

from app.repositories.base import BaseRepository


class FarmRepository(BaseRepository):

    # --------------------------------------------------
    # CREATE FARM
    # --------------------------------------------------

    def create_farm(
        self,
        organisation_id: int,
        farm_data: dict[str, Any],
    ) -> dict[str, Any]:

        query = """
            INSERT INTO dbo.Farms (
                OrganisationID,
                FarmName,
                FarmCode,
                Description,
                Address,
                City,
                State,
                Country,
                Pincode,
                Latitude,
                Longitude,
                TotalArea,
                AreaUnit,
                FarmingType,
                TimeZone
            )
            OUTPUT
                INSERTED.FarmID,
                INSERTED.OrganisationID,
                INSERTED.FarmName,
                INSERTED.FarmCode,
                INSERTED.Description,
                INSERTED.Address,
                INSERTED.City,
                INSERTED.State,
                INSERTED.Country,
                INSERTED.Pincode,
                INSERTED.Latitude,
                INSERTED.Longitude,
                INSERTED.TotalArea,
                INSERTED.AreaUnit,
                INSERTED.FarmingType,
                INSERTED.TimeZone,
                INSERTED.IsActive,
                INSERTED.CreatedAt,
                INSERTED.UpdatedAt
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?
            )
        """

        values = (
            organisation_id,
            farm_data["farm_name"],
            farm_data["farm_code"],
            farm_data.get("description"),
            farm_data.get("address"),
            farm_data.get("city"),
            farm_data.get("state"),
            farm_data["country"],
            farm_data.get("pincode"),
            farm_data.get("latitude"),
            farm_data.get("longitude"),
            farm_data.get("total_area"),
            farm_data.get("area_unit"),
            farm_data.get("farming_type"),
            farm_data["time_zone"],
        )

        cursor = self.connection.cursor()

        try:
            cursor.execute(query, values)

            row = cursor.fetchone()

            if row is None:
                raise RuntimeError("Farm creation failed.")

            columns = [column[0] for column in cursor.description]
            farm = dict(zip(columns, row))

            self.connection.commit()

            return farm

        except Exception:
            self.connection.rollback()
            raise

        finally:
            cursor.close()

    # --------------------------------------------------
    # GET FARM BY ID AND ORGANISATION
    # --------------------------------------------------

    def get_by_id(
        self,
        farm_id: int,
        organisation_id: int,
    ) -> dict[str, Any] | None:

        query = """
            SELECT *
            FROM dbo.Farms
            WHERE FarmID = ?
              AND OrganisationID = ?
              AND IsActive = 1
        """

        return self.fetch_one(
            query,
            (farm_id, organisation_id),
        )

    # --------------------------------------------------
    # GET ALL FARMS BY ORGANISATION
    # --------------------------------------------------

    def get_all_by_organisation(
        self,
        organisation_id: int,
    ) -> list[dict[str, Any]]:

        query = """
            SELECT *
            FROM dbo.Farms
            WHERE OrganisationID = ?
              AND IsActive = 1
            ORDER BY CreatedAt DESC
        """

        return self.fetch_all(
            query,
            (organisation_id,),
        )

    # --------------------------------------------------
    # CHECK FARM CODE
    # --------------------------------------------------

    def farm_code_exists(
        self,
        organisation_id: int,
        farm_code: str,
    ) -> bool:

        query = """
            SELECT 1 AS FarmExists
            FROM dbo.Farms
            WHERE OrganisationID = ?
              AND FarmCode = ?
        """

        return self.fetch_one(
            query,
            (organisation_id, farm_code),
        ) is not None

    # --------------------------------------------------
    # UPDATE FARM
    # --------------------------------------------------

    def update_farm(
        self,
        farm_id: int,
        organisation_id: int,
        farm_data: dict[str, Any],
    ) -> dict[str, Any] | None:

        query = """
            UPDATE dbo.Farms
            SET
                FarmName = ?,
                Description = ?,
                Address = ?,
                City = ?,
                State = ?,
                Country = ?,
                Pincode = ?,
                Latitude = ?,
                Longitude = ?,
                TotalArea = ?,
                AreaUnit = ?,
                FarmingType = ?,
                TimeZone = ?,
                UpdatedAt = SYSUTCDATETIME()
            WHERE FarmID = ?
              AND OrganisationID = ?
              AND IsActive = 1
        """

        values = (
            farm_data["farm_name"],
            farm_data.get("description"),
            farm_data.get("address"),
            farm_data.get("city"),
            farm_data.get("state"),
            farm_data["country"],
            farm_data.get("pincode"),
            farm_data.get("latitude"),
            farm_data.get("longitude"),
            farm_data.get("total_area"),
            farm_data.get("area_unit"),
            farm_data.get("farming_type"),
            farm_data["time_zone"],
            farm_id,
            organisation_id,
        )

        affected_rows = self.execute(query, values)

        if affected_rows == 0:
            return None

        return self.get_by_id(farm_id, organisation_id)

    # --------------------------------------------------
    # SOFT DELETE FARM
    # --------------------------------------------------

    def deactivate_farm(
        self,
        farm_id: int,
        organisation_id: int,
    ) -> bool:

        query = """
            UPDATE dbo.Farms
            SET
                IsActive = 0,
                UpdatedAt = SYSUTCDATETIME()
            WHERE FarmID = ?
              AND OrganisationID = ?
              AND IsActive = 1
        """

        affected_rows = self.execute(
            query,
            (farm_id, organisation_id),
        )

        return affected_rows > 0
