
# app/core/config.py

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Tower Farming API"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = True

    # MongoDB
    MONGODB_URI: str = "mongodb://localhost:27017/"
    MONGODB_DATABASE: str = "tower_farming"

    # Azure SQL Server
    SQL_SERVER_HOST: str = ""
    SQL_SERVER_PORT: int = 1433
    SQL_SERVER_DATABASE: str = "tower_farming"
    SQL_SERVER_USERNAME: str = ""
    SQL_SERVER_PASSWORD: str = ""
    SQL_SERVER_DRIVER: str = "ODBC Driver 18 for SQL Server"
    SQL_SERVER_ENCRYPT: str = "yes"
    SQL_SERVER_TRUST_CERTIFICATE: str = "no"

    # Authentication
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # MQTT Broker
    MQTT_BROKER_HOST: str = "localhost"
    MQTT_BROKER_PORT: int = 1883
    MQTT_USERNAME: str = ""
    MQTT_PASSWORD: str = ""
    MQTT_CLIENT_ID: str = "tower_farming_backend"
    MQTT_KEEPALIVE: int = 60
    MQTT_QOS: int = 1
    MQTT_ENABLED: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
