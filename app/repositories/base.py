
# app/repositories/base.py

from typing import Any

import pyodbc


class BaseRepository:
    """
    Base repository for Azure SQL database operations.
    """

    def __init__(self, connection: pyodbc.Connection):
        self.connection = connection

    def fetch_one(
        self,
        query: str,
        params: tuple = ()
    ) -> dict[str, Any] | None:

        cursor = self.connection.cursor()

        try:
            cursor.execute(query, params)
            row = cursor.fetchone()

            if row is None:
                return None

            columns = [column[0] for column in cursor.description]

            return dict(zip(columns, row))

        finally:
            cursor.close()

    def fetch_all(
        self,
        query: str,
        params: tuple = ()
    ) -> list[dict[str, Any]]:

        cursor = self.connection.cursor()

        try:
            cursor.execute(query, params)

            columns = [column[0] for column in cursor.description]

            return [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

        finally:
            cursor.close()

    def execute(
        self,
        query: str,
        params: tuple = ()
    ) -> int:

        cursor = self.connection.cursor()

        try:
            cursor.execute(query, params)
            affected_rows = cursor.rowcount

            self.connection.commit()

            return affected_rows

        except Exception:
            self.connection.rollback()
            raise

        finally:
            cursor.close()
