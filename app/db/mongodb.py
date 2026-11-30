
from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import settings


# Create a MongoDB client
client = MongoClient(
    settings.MONGODB_URI,
    serverSelectionTimeoutMS=3000,
    connectTimeoutMS=3000,
)


def get_database() -> Database:
    """Return the Tower Farming database."""
    return client[settings.MONGODB_DATABASE]


def check_mongodb_connection() -> bool:
    """Verify that MongoDB is reachable and authentication works."""
    client.admin.command("ping")
    return True


def close_mongodb_connection() -> None:
    """Close the MongoDB client when the application shuts down."""
    client.close()
