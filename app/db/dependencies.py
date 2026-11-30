
# app/db/dependencies.py

from collections.abc import Generator

import pyodbc

from app.db.sql_server import get_sql_server_connection


def get_sql_db() -> Generator[pyodbc.Connection, None, None]:
    """
    Provide a SQL Server connection to FastAPI endpoints.

    The connection is automatically closed after
    the request has finished.
    """

    connection = None

    try:
        connection = get_sql_server_connection()
        yield connection

    finally:
        if connection is not None:
            connection.close()
