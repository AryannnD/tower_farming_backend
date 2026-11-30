
from typing import Any

from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):

    # --------------------------------------------------
    # GET USER BY EMAIL
    # --------------------------------------------------

    def get_by_email(self, email: str) -> dict[str, Any] | None:
        query = """
            SELECT
                UserID,
                FullName,
                Email,
                PasswordHash,
                Phone,
                IsActive,
                IsEmailVerified,
                IsSuperAdmin,
                LastLoginAt,
                CreatedAt,
                UpdatedAt
            FROM dbo.Users
            WHERE Email = ?
        """

        return self.fetch_one(query, (email,))

    # --------------------------------------------------
    # GET USER BY ID
    # --------------------------------------------------

    def get_by_id(self, user_id: int) -> dict[str, Any] | None:
        query = """
            SELECT
                UserID,
                FullName,
                Email,
                PasswordHash,
                Phone,
                IsActive,
                IsEmailVerified,
                IsSuperAdmin,
                LastLoginAt,
                CreatedAt,
                UpdatedAt
            FROM dbo.Users
            WHERE UserID = ?
        """

        return self.fetch_one(query, (user_id,))

    # --------------------------------------------------
    # CHECK IF EMAIL EXISTS
    # --------------------------------------------------

    def email_exists(self, email: str) -> bool:
        query = """
            SELECT 1 AS UserExists
            FROM dbo.Users
            WHERE Email = ?
        """

        return self.fetch_one(query, (email,)) is not None

    # --------------------------------------------------
    # CREATE USER
    # --------------------------------------------------

    def create_user(
        self,
        full_name: str,
        email: str,
        password_hash: str,
        phone: str | None = None,
    ) -> dict[str, Any]:

        query = """
            INSERT INTO dbo.Users (
                FullName,
                Email,
                PasswordHash,
                Phone
            )
            OUTPUT
                INSERTED.UserID,
                INSERTED.FullName,
                INSERTED.Email,
                INSERTED.Phone,
                INSERTED.IsActive,
                INSERTED.IsEmailVerified,
                INSERTED.IsSuperAdmin,
                INSERTED.CreatedAt,
                INSERTED.UpdatedAt
            VALUES (?, ?, ?, ?)
        """

        cursor = self.connection.cursor()

        try:
            cursor.execute(
                query,
                (full_name, email, password_hash, phone),
            )

            row = cursor.fetchone()

            if row is None:
                raise RuntimeError("User creation did not return a record.")

            columns = [column[0] for column in cursor.description]
            user = dict(zip(columns, row))

            self.connection.commit()

            return user

        except Exception:
            self.connection.rollback()
            raise

        finally:
            cursor.close()

    # --------------------------------------------------
    # CREATE USER WITH ORGANISATION MEMBERSHIP
    # --------------------------------------------------

    def create_user_with_organisation_membership(
        self,
        full_name: str,
        email: str,
        password_hash: str,
        organisation_id: int,
        role_id: int = 2,
        phone: str | None = None,
    ) -> dict[str, Any]:

        cursor = self.connection.cursor()

        try:
            user_query = """
                INSERT INTO dbo.Users (
                    FullName,
                    Email,
                    PasswordHash,
                    Phone
                )
                OUTPUT
                    INSERTED.UserID,
                    INSERTED.FullName,
                    INSERTED.Email,
                    INSERTED.Phone,
                    INSERTED.IsActive,
                    INSERTED.IsEmailVerified,
                    INSERTED.IsSuperAdmin,
                    INSERTED.CreatedAt,
                    INSERTED.UpdatedAt
                VALUES (?, ?, ?, ?)
            """

            cursor.execute(
                user_query,
                (full_name, email, password_hash, phone),
            )

            row = cursor.fetchone()

            if row is None:
                raise RuntimeError("User creation failed.")

            columns = [column[0] for column in cursor.description]
            created_user = dict(zip(columns, row))

            user_id = int(created_user["UserID"])

            membership_query = """
                INSERT INTO dbo.OrganisationMembers (
                    OrganisationID,
                    UserID,
                    RoleID
                )
                VALUES (?, ?, ?)
            """

            cursor.execute(
                membership_query,
                (organisation_id, user_id, role_id),
            )

            self.connection.commit()

            return created_user

        except Exception:
            self.connection.rollback()
            raise

        finally:
            cursor.close()

    # --------------------------------------------------
    # GET USER'S ORGANISATION MEMBERSHIP AND ROLE
    # --------------------------------------------------


    # --------------------------------------------------
    # GET USER'S ORGANISATION MEMBERSHIP AND ROLE
    # --------------------------------------------------


    # --------------------------------------------------
    # GET USER'S ORGANISATION MEMBERSHIP AND ROLE
    # --------------------------------------------------

    def get_organisation_membership(
        self,
        user_id: int,
        organisation_id: int,
    ) -> dict[str, Any] | None:

        query = """
            SELECT
                om.MembershipID,
                om.OrganisationID,
                om.UserID,
                om.RoleID,
                r.RoleName,
                om.IsActive,
                om.JoinedAt,
                o.OrganisationName
            FROM dbo.OrganisationMembers om
            INNER JOIN dbo.Roles r
                ON om.RoleID = r.RoleID
            INNER JOIN dbo.Organisations o
                ON om.OrganisationID = o.OrganisationID
            WHERE om.UserID = ?
              AND om.OrganisationID = ?
              AND om.IsActive = 1
        """

        return self.fetch_one(
            query,
            (user_id, organisation_id),
        )


    # --------------------------------------------------
    # GET USER'S ORGANISATION PERMISSIONS
    # --------------------------------------------------

    def get_organisation_permissions(
        self,
        user_id: int,
        organisation_id: int,
    ) -> list[str]:

        query = """
            SELECT DISTINCT
                p.PermissionName
            FROM dbo.OrganisationMembers om
            INNER JOIN dbo.RolePermissions rp
                ON om.RoleID = rp.RoleID
            INNER JOIN dbo.Permissions p
                ON rp.PermissionID = p.PermissionID
            WHERE om.UserID = ?
              AND om.OrganisationID = ?
              AND om.IsActive = 1
        """

        rows = self.fetch_all(
            query,
            (user_id, organisation_id),
        )

        return [
            row["PermissionName"]
            for row in rows
        ]


    # --------------------------------------------------
    # UPDATE LAST LOGIN
    # --------------------------------------------------

    def update_last_login(self, user_id: int) -> int:
        query = """
            UPDATE dbo.Users
            SET
                LastLoginAt = SYSUTCDATETIME(),
                UpdatedAt = SYSUTCDATETIME()
            WHERE UserID = ?
        """

        return self.execute(query, (user_id,))
