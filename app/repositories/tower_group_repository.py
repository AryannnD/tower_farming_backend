
from typing import Any

from app.repositories.base import BaseRepository


class TowerGroupRepository(BaseRepository):

    # --------------------------------------------------
    # CREATE TOWER GROUP
    # --------------------------------------------------

    def create_tower_group(
        self,
        farm_id: int,
        group_data: dict[str, Any],
    ) -> dict[str, Any]:

        query = """
            INSERT INTO dbo.TowerGroups (
                FarmID,
                GroupName,
                GroupCode,
                Description,
                CropName,
                CropVariety,
                NutrientTankName,
                NutrientTankCapacity,
                NutrientTankCapacityUnit
            )
            OUTPUT
                INSERTED.TowerGroupID,
                INSERTED.FarmID,
                INSERTED.GroupName,
                INSERTED.GroupCode,
                INSERTED.Description,
                INSERTED.CropName,
                INSERTED.CropVariety,
                INSERTED.NutrientTankName,
                INSERTED.NutrientTankCapacity,
                INSERTED.NutrientTankCapacityUnit,
                INSERTED.Status,
                INSERTED.IsActive,
                INSERTED.CreatedAt,
                INSERTED.UpdatedAt
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        values = (
            farm_id,
            group_data["group_name"],
            group_data["group_code"],
            group_data.get("description"),
            group_data.get("crop_name"),
            group_data.get("crop_variety"),
            group_data.get("nutrient_tank_name"),
            group_data.get("nutrient_tank_capacity"),
            group_data.get("nutrient_tank_capacity_unit"),
        )

        cursor = self.connection.cursor()

        try:
            cursor.execute(query, values)
            row = cursor.fetchone()

            if row is None:
                raise RuntimeError("Tower group creation failed.")

            columns = [column[0] for column in cursor.description]
            tower_group = dict(zip(columns, row))

            self.connection.commit()

            return tower_group

        except Exception:
            self.connection.rollback()
            raise

        finally:
            cursor.close()

    # --------------------------------------------------
    # GET TOWER GROUP BY ID AND FARM
    # --------------------------------------------------

    def get_by_id(
        self,
        tower_group_id: int,
        farm_id: int,
    ) -> dict[str, Any] | None:

        query = """
            SELECT *
            FROM dbo.TowerGroups
            WHERE TowerGroupID = ?
              AND FarmID = ?
              AND IsActive = 1
        """

        return self.fetch_one(
            query,
            (tower_group_id, farm_id),
        )

    # --------------------------------------------------
    # GET ALL TOWER GROUPS BY FARM
    # --------------------------------------------------

    def get_all_by_farm(
        self,
        farm_id: int,
    ) -> list[dict[str, Any]]:

        query = """
            SELECT *
            FROM dbo.TowerGroups
            WHERE FarmID = ?
              AND IsActive = 1
            ORDER BY CreatedAt DESC
        """

        return self.fetch_all(
            query,
            (farm_id,),
        )

    # --------------------------------------------------
    # CHECK GROUP CODE
    # --------------------------------------------------

    def group_code_exists(
        self,
        farm_id: int,
        group_code: str,
    ) -> bool:

        query = """
            SELECT 1 AS GroupExists
            FROM dbo.TowerGroups
            WHERE FarmID = ?
              AND GroupCode = ?
        """

        return self.fetch_one(
            query,
            (farm_id, group_code),
        ) is not None

    # --------------------------------------------------
    # UPDATE TOWER GROUP
    # --------------------------------------------------

    def update_tower_group(
        self,
        tower_group_id: int,
        farm_id: int,
        group_data: dict[str, Any],
    ) -> dict[str, Any] | None:

        query = """
            UPDATE dbo.TowerGroups
            SET
                GroupName = ?,
                Description = ?,
                CropName = ?,
                CropVariety = ?,
                NutrientTankName = ?,
                NutrientTankCapacity = ?,
                NutrientTankCapacityUnit = ?,
                Status = ?,
                UpdatedAt = SYSUTCDATETIME()
            WHERE TowerGroupID = ?
              AND FarmID = ?
              AND IsActive = 1
        """

        values = (
            group_data["group_name"],
            group_data.get("description"),
            group_data.get("crop_name"),
            group_data.get("crop_variety"),
            group_data.get("nutrient_tank_name"),
            group_data.get("nutrient_tank_capacity"),
            group_data.get("nutrient_tank_capacity_unit"),
            group_data["status"],
            tower_group_id,
            farm_id,
        )

        affected_rows = self.execute(query, values)

        if affected_rows == 0:
            return None

        return self.get_by_id(tower_group_id, farm_id)

    # --------------------------------------------------
    # SOFT DELETE TOWER GROUP
    # --------------------------------------------------

    def deactivate_tower_group(
        self,
        tower_group_id: int,
        farm_id: int,
    ) -> bool:

        query = """
            UPDATE dbo.TowerGroups
            SET
                IsActive = 0,
                UpdatedAt = SYSUTCDATETIME()
            WHERE TowerGroupID = ?
              AND FarmID = ?
              AND IsActive = 1
        """

        affected_rows = self.execute(
            query,
            (tower_group_id, farm_id),
        )

        return affected_rows > 0
