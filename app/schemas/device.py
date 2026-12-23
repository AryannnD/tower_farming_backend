
from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


DeviceStatus = Literal[
    "planned",
    "inactive",
    "maintenance",
    "offline",
    "online",
]


class DeviceBase(BaseModel):
    """Common device fields."""

    device_name: str = Field(
        ...,
        alias="DeviceName",
        min_length=1,
        max_length=150,
    )

    device_code: str = Field(
        ...,
        alias="DeviceCode",
        min_length=1,
        max_length=100,
    )

    device_type: str = Field(
        ...,
        alias="DeviceType",
        min_length=1,
        max_length=50,
    )

    tower_group_id: Optional[int] = Field(default=None, alias="TowerGroupID", gt=0)
    tower_id: Optional[int] = Field(default=None, alias="TowerID", gt=0)

    manufacturer: Optional[str] = Field(default=None, alias="Manufacturer", max_length=150)
    model_number: Optional[str] = Field(default=None, alias="ModelNumber", max_length=100)
    serial_number: Optional[str] = Field(default=None, alias="SerialNumber", max_length=150)
    firmware_version: Optional[str] = Field(default=None, alias="FirmwareVersion", max_length=100)
    hardware_version: Optional[str] = Field(default=None, alias="HardwareVersion", max_length=100)
    mac_address: Optional[str] = Field(default=None, alias="MACAddress", max_length=50)
    ip_address: Optional[str] = Field(default=None, alias="IPAddress", max_length=50)
    communication_protocol: Optional[str] = Field(default=None, alias="CommunicationProtocol", max_length=50)
    mqtt_client_id: Optional[str] = Field(default=None, alias="MQTTClientID", max_length=150)

    installation_date: Optional[date] = Field(default=None, alias="InstallationDate")


class DeviceCreate(DeviceBase):
    """Request schema for registering a device."""

    credentials_secret_ref: Optional[str] = Field(
        default=None,
        alias="CredentialsSecretRef",
        max_length=500,
    )

    status: DeviceStatus = Field(default="planned", alias="Status")

    @model_validator(mode="after")
    def validate_device_assignment(self):
        if self.tower_group_id is not None and self.tower_id is not None:
            raise ValueError(
                "A device cannot be assigned to both a tower and a tower group."
            )
        return self


class DeviceUpdate(BaseModel):
    """Request schema for updating device information."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    device_name: Optional[str] = Field(default=None, alias="DeviceName", min_length=1, max_length=150)
    device_code: Optional[str] = Field(default=None, alias="DeviceCode", min_length=1, max_length=100)
    device_type: Optional[str] = Field(default=None, alias="DeviceType", min_length=1, max_length=50)

    tower_group_id: Optional[int] = Field(default=None, alias="TowerGroupID", gt=0)
    tower_id: Optional[int] = Field(default=None, alias="TowerID", gt=0)

    manufacturer: Optional[str] = Field(default=None, alias="Manufacturer", max_length=150)
    model_number: Optional[str] = Field(default=None, alias="ModelNumber", max_length=100)
    serial_number: Optional[str] = Field(default=None, alias="SerialNumber", max_length=150)
    firmware_version: Optional[str] = Field(default=None, alias="FirmwareVersion", max_length=100)
    hardware_version: Optional[str] = Field(default=None, alias="HardwareVersion", max_length=100)
    mac_address: Optional[str] = Field(default=None, alias="MACAddress", max_length=50)
    ip_address: Optional[str] = Field(default=None, alias="IPAddress", max_length=50)
    communication_protocol: Optional[str] = Field(default=None, alias="CommunicationProtocol", max_length=50)
    mqtt_client_id: Optional[str] = Field(default=None, alias="MQTTClientID", max_length=150)

    credentials_secret_ref: Optional[str] = Field(default=None, alias="CredentialsSecretRef", max_length=500)
    installation_date: Optional[date] = Field(default=None, alias="InstallationDate")

    @model_validator(mode="after")
    def validate_required_fields(self):
        if "device_name" in self.model_fields_set and self.device_name is None:
            raise ValueError("Device name cannot be null.")

        if "device_type" in self.model_fields_set and self.device_type is None:
            raise ValueError("Device type cannot be null.")

        if "device_code" in self.model_fields_set and self.device_code is None:
            raise ValueError("Device code cannot be null.")

        return self


class DeviceStatusUpdate(BaseModel):
    """Request schema for changing device status."""

    status: DeviceStatus = Field(alias="Status")


class DeviceResponse(BaseModel):
    """Public API response schema. Does not expose secret references."""

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    device_id: int = Field(alias="DeviceID")
    organisation_id: int = Field(alias="OrganisationID")

    device_name: str = Field(alias="DeviceName")
    device_code: str = Field(alias="DeviceCode")
    device_type: str = Field(alias="DeviceType")

    tower_group_id: Optional[int] = Field(default=None, alias="TowerGroupID")
    tower_id: Optional[int] = Field(default=None, alias="TowerID")

    manufacturer: Optional[str] = Field(default=None, alias="Manufacturer")
    model_number: Optional[str] = Field(default=None, alias="ModelNumber")
    serial_number: Optional[str] = Field(default=None, alias="SerialNumber")
    firmware_version: Optional[str] = Field(default=None, alias="FirmwareVersion")
    hardware_version: Optional[str] = Field(default=None, alias="HardwareVersion")
    mac_address: Optional[str] = Field(default=None, alias="MACAddress")
    ip_address: Optional[str] = Field(default=None, alias="IPAddress")
    communication_protocol: Optional[str] = Field(default=None, alias="CommunicationProtocol")
    mqtt_client_id: Optional[str] = Field(default=None, alias="MQTTClientID")

    installation_date: Optional[date] = Field(default=None, alias="InstallationDate")

    status: DeviceStatus = Field(alias="Status")
    last_seen_at: Optional[datetime] = Field(default=None, alias="LastSeenAt")

    is_active: bool = Field(alias="IsActive")
    created_at: datetime = Field(alias="CreatedAt")
    updated_at: datetime = Field(alias="UpdatedAt")
