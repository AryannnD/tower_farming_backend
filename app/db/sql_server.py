import pyodbc

from app.core.config import settings


def get_sql_server_connection():
    """
    Create and return a connection to Azure SQL Database.
    """

    if not settings.SQL_SERVER_HOST:
        raise ValueError("SQL_SERVER_HOST is not configured.")

    if not settings.SQL_SERVER_USERNAME:
        raise ValueError("SQL_SERVER_USERNAME is not configured.")

    if not settings.SQL_SERVER_PASSWORD:
        raise ValueError("SQL_SERVER_PASSWORD is not configured.")

    connection_string = (
        f"DRIVER={{{settings.SQL_SERVER_DRIVER}}};"
        f"SERVER=tcp:{settings.SQL_SERVER_HOST},{settings.SQL_SERVER_PORT};"
        f"DATABASE={settings.SQL_SERVER_DATABASE};"
        f"UID={settings.SQL_SERVER_USERNAME};"
        f"PWD={settings.SQL_SERVER_PASSWORD};"
        f"Encrypt={settings.SQL_SERVER_ENCRYPT};"
        f"TrustServerCertificate={settings.SQL_SERVER_TRUST_CERTIFICATE};"
        "Connection Timeout=30;"
    )

    connection = pyodbc.connect(
        connection_string,
        timeout=30,
    )

    return connection


def check_sql_server_connection() -> bool:
    """
    Verify the Azure SQL Database connection.
    """

    connection = None

    try:
        connection = get_sql_server_connection()

        cursor = connection.cursor()
        cursor.execute("SELECT 1")

        result = cursor.fetchone()

        return result[0] == 1

    finally:
        if connection:
            connection.close()