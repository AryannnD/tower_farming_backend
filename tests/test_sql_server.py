
# tests/test_sql_server.py

from app.db.sql_server import get_sql_server_connection


def test_sql_server_connection():

    connection = None

    try:
        connection = get_sql_server_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                DB_NAME() AS DatabaseName,
                GETDATE() AS CurrentServerTime,
                @@VERSION AS SQLServerVersion
        """)

        result = cursor.fetchone()

        print("\nAzure SQL Connection Successful!")
        print("Database:", result.DatabaseName)
        print("Server Time:", result.CurrentServerTime)
        print("SQL Server Version:", result.SQLServerVersion)

        assert result.DatabaseName == "tower_farming_db"

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    test_sql_server_connection()
