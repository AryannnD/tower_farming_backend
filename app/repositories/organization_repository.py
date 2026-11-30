from typing import Any

from app.repositories.base import BaseRepository


class OrganizationRepository(BaseRepository):
    """Repository for dbo.Organisations."""

    def create_organization(
        self,
        organisation_name: str,
        organisation_code: str,
        email: str | None = None,
        phone: str | None = None,
        address: str | None = None,
        city: str | None = None,
        state: str | None = None,
        country: str = "India",
    ) -> dict[str, Any]:

        query = """
            INSERT INTO dbo.Organisations (
                OrganisationName,
                OrganisationCode,
                Email,
                Phone,
                Address,
                City,
                State,
                Country
            )
            OUTPUT
                INSERTED.OrganisationID,
                INSERTED.OrganisationName,
                INSERTED.OrganisationCode,
                INSERTED.Email,
                INSERTED.Phone,
                INSERTED.Address,
                INSERTED.City,
                INSERTED.State,
                INSERTED.Country,
                INSERTED.IsActive,
                INSERTED.CreatedAt
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """

        cursor = self.connection.cursor()

        try:
            cursor.execute(
                query,
                (
                    organisation_name,
                    organisation_code,
                    email,
                    phone,
                    address,
                    city,
                    state,
                    country,
                ),
            )

            row = cursor.fetchone()

            if row is None:
                raise RuntimeError(
                    "Organisation creation returned no record."
                )

            columns = [column[0] for column in cursor.description]
            result = dict(zip(columns, row))

            self.connection.commit()

            return result

        except Exception:
            self.connection.rollback()
            raise

        finally:
            cursor.close()

    def get_by_id(self, organisation_id: int):
        query = """
            SELECT
                OrganisationID,
                OrganisationName,
                OrganisationCode,
                Email,
                Phone,
                Address,
                City,
                State,
                Country,
                IsActive,
                CreatedAt
            FROM dbo.Organisations
            WHERE OrganisationID = ?
        """

        return self.fetch_one(query, (organisation_id,))

    def get_by_code(self, organisation_code: str):
        query = """
            SELECT OrganisationID
            FROM dbo.Organisations
            WHERE OrganisationCode = ?
        """

        return self.fetch_one(query, (organisation_code,))