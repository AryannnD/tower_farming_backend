
from typing import Any

from app.repositories.base import BaseRepository


class TowerRepository(BaseRepository):

    # --------------------------------------------------
    # CREATE TOWER
    # --------------------------------------------------

    def create_tower(
        self,
        farm_id: int,
        tower_data: dict[str, Any],
    ) -> dict[str, Any]:

        query = """
            INSERT INTO dbo.Towers (
                FarmID,
                TowerGroupID,
                TowerName,
                TowerCode,
                TowerType,
                GrowingSystem,
                Manufacturer,
                ModelNumber,
                TotalPlantingSites,
                ActivePlantingSites,
                Height,
                HeightUnit,
                InstallationDate,
                CommissioningDate,
                Status
            )
            OUTPUT
                INSERTED.TowerID,
                INSERTED.FarmID,
                INSERTED.TowerGroupID,
                INSERTED.TowerName,
                INSERTED.TowerCode,
                INSERTED.TowerType,
                INSERTED.GrowingSystem,
                INSERTED.Manufacturer,
                INSERTED.ModelNumber,
                INSERTED.TotalPlantingSites,
                INSERTED.ActivePlantingSites,
                INSERTED.Height,
                INSERTED.HeightUnit,
                INSERTED.InstallationDate,
                INSERTED.CommissioningDate,
                INSERTED.Status,
                INSERTED.IsActive,
                INSERTED.CreatedAt,
                INSERTED.UpdatedAt
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?
            )
        """

        values = (
            farm_id,
            tower_data.get("tower_group_id"),
            tower_data["tower_name"],
            tower_data["tower_code"],
            tower_data["tower_type"],
            tower_data.get("growing_system"),
            tower_data.get("manufacturer"),
            tower_data.get("model_number"),
            tower_data.get("total_planting_sites", 0),
            tower_data.get("active_planting_sites", 0),
            tower_data.get("height"),
            tower_data.get("height_unit"),
            tower_data.get("installation_date"),
            tower_data.get("commissioning_date"),
            tower_data.get("status", "planned"),
        )

        cursor = self.connection.cursor()

        try:
            cursor.execute(query, values)

            row = cursor.fetchone()

            if row is None:
                raise RuntimeError("Tower creation failed.")

            columns = [column[0] for column in cursor.description]
            tower = dict(zip(columns, row))

            self.connection.commit()

            return tower

        except Exception:
            self.connection.rollback()
            raise

        finally:
            cursor.close()

    # --------------------------------------------------
    # GET TOWER BY ID AND FARM
    # --------------------------------------------------

    def get_by_id(
        self,
        tower_id: int,
        farm_id: int,
    ) -> dict[str, Any] | None:

        query = """
            SELECT *
            FROM dbo.Towers
            WHERE TowerID = ?
              AND FarmID = ?
              AND IsActive = 1
        """

        return self.fetch_one(query, (tower_id, farm_id))

    # --------------------------------------------------
    # GET ALL TOWERS BY FARM
    # --------------------------------------------------

    def get_all_by_farm(
        self,
        farm_id: int,
    ) -> list[dict[str, Any]]:

        query = """
            SELECT *
            FROM dbo.Towers
            WHERE FarmID = ?
              AND IsActive = 1
            ORDER BY CreatedAt DESC
        """

        return self.fetch_all(query, (farm_id,))

    # --------------------------------------------------
    # CHECK TOWER CODE
    # --------------------------------------------------

    def tower_code_exists(
        self,
        farm_id: int,
        tower_code: str,
    ) -> bool:

        query = """
            SELECT 1 AS TowerExists
            FROM dbo.Towers
            WHERE FarmID = ?
              AND TowerCode = ?
        """

        return self.fetch_one(query, (farm_id, tower_code)) is not None

    # --------------------------------------------------
    # UPDATE TOWER
    # --------------------------------------------------

    def update_tower(
        self,
        tower_id: int,
        farm_id: int,
        tower_data: dict[str, Any],
    ) -> dict[str, Any] | None:

        query = """
            UPDATE dbo.Towers
            SET
                TowerGroupID = ?,
                TowerName = ?,
                TowerType = ?,
                GrowingSystem = ?,
                Manufacturer = ?,
                ModelNumber = ?,
                TotalPlantingSites = ?,
                ActivePlantingSites = ?,
                Height = ?,
                HeightUnit = ?,
                InstallationDate = ?,
                CommissioningDate = ?,
                Status = ?,
                UpdatedAt = SYSUTCDATETIME()
            WHERE TowerID = ?
              AND FarmID = ?
              AND IsActive = 1
        """

        values = (
            tower_data.get("tower_group_id"),
            tower_data["tower_name"],
            tower_data["tower_type"],
            tower_data.get("growing_system"),
            tower_data.get("manufacturer"),
            tower_data.get("model_number"),
            tower_data.get("total_planting_sites", 0),
            tower_data.get("active_planting_sites", 0),
            tower_data.get("height"),
            tower_data.get("height_unit"),
            tower_data.get("installation_date"),
            tower_data.get("commissioning_date"),
            tower_data.get("status", "planned"),
            tower_id,
            farm_id,
        )

        affected_rows = self.execute(query, values)

        if affected_rows == 0:
            return None

        return self.get_by_id(tower_id, farm_id)

    # --------------------------------------------------
    # SOFT DELETE TOWER
    # --------------------------------------------------

    def deactivate_tower(
        self,
        tower_id: int,
        farm_id: int,
    ) -> bool:

        query = """
            UPDATE dbo.Towers
            SET
                IsActive = 0,
                UpdatedAt = SYSUTCDATETIME()
            WHERE TowerID = ?
              AND FarmID = ?
              AND IsActive = 1
        """

        affected_rows = self.execute(
            query,
            (tower_id, farm_id),
        )

        return affected_rows > 0
