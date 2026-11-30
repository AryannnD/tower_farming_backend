
# tests/test_sql_repository.py

from app.db.sql_server import get_sql_server_connection
from app.repositories.base import BaseRepository


def test_base_repository():

    connection = get_sql_server_connection()

    try:
        repository = BaseRepository(connection)

        result = repository.fetch_one("""
            SELECT
                DB_NAME() AS DatabaseName,
                1 AS ConnectionStatus
        """)

        print("\nRepository Test Successful!")
        print(result)

        assert result["DatabaseName"] == "tower_farming_db"
        assert result["ConnectionStatus"] == 1

    finally:
        connection.close()


if __name__ == "__main__":
    test_base_repository()
