
import json

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


SensorStatus = Literal[
    "active",
    "inactive",
    "maintenance",
    "faulty",
]


class SensorBase(BaseModel):
    """Common sensor fields."""

    sensor_name: str = Field(
        ...,
        alias="SensorName",
        min_length=1,
        max_length=150,
    )

    sensor_code: str = Field(
        ...,
        alias="SensorCode",
        min_length=1,
        max_length=100,
    )

    sensor_type: str = Field(
        ...,
        alias="SensorType",
        min_length=1,
        max_length=100,
    )

    measurement_parameter: str = Field(
        ...,
        alias="MeasurementParameter",
        min_length=1,
        max_length=100,
    )

    device_id: int = Field(
        ...,
        alias="DeviceID",
        gt=0,
    )

    farm_id: Optional[int] = Field(
        default=None,
        alias="FarmID",
        gt=0,
    )

    tower_group_id: Optional[int] = Field(
        default=None,
        alias="TowerGroupID",
        gt=0,
    )

    tower_id: Optional[int] = Field(
        default=None,
        alias="TowerID",
        gt=0,
    )

    nutrient_tank_id: Optional[int] = Field(
        default=None,
        alias="NutrientTankID",
        gt=0,
    )

    measurement_unit: Optional[str] = Field(
        default=None,
        alias="MeasurementUnit",
        max_length=50,
    )

    manufacturer: Optional[str] = Field(
        default=None,
        alias="Manufacturer",
        max_length=150,
    )

    model_number: Optional[str] = Field(
        default=None,
        alias="ModelNumber",
        max_length=100,
    )

    serial_number: Optional[str] = Field(
        default=None,
        alias="SerialNumber",
        max_length=150,
    )

    communication_interface: Optional[str] = Field(
        default=None,
        alias="CommunicationInterface",
        max_length=50,
    )

    modbus_address: Optional[int] = Field(
        default=None,
        alias="ModbusAddress",
        ge=1,
        le=247,
    )

    register_configuration: Optional[dict] = Field(
        default=None,
        alias="RegisterConfiguration",
    )

    calibration_date: Optional[date] = Field(
        default=None,
        alias="CalibrationDate",
    )

    next_calibration_date: Optional[date] = Field(
        default=None,
        alias="NextCalibrationDate",
    )

    installation_date: Optional[date] = Field(
        default=None,
        alias="InstallationDate",
    )

    @model_validator(mode="after")
    def validate_location(self):

        locations = [
            self.farm_id,
            self.tower_group_id,
            self.tower_id,
        ]

        selected_locations = [
            location
            for location in locations
            if location is not None
        ]

        if len(selected_locations) != 1:
            raise ValueError(
                "Exactly one location must be selected: "
                "FarmID, TowerGroupID, or TowerID."
            )

        return self


class SensorCreate(SensorBase):
    """Request schema for registering a sensor."""

    status: SensorStatus = Field(
        default="active",
        alias="Status",
    )


class SensorUpdate(BaseModel):
    """Request schema for updating sensor information."""

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
    )

    device_id: Optional[int] = Field(
        default=None,
        alias="DeviceID",
        gt=0,
    )

    farm_id: Optional[int] = Field(
        default=None,
        alias="FarmID",
        gt=0,
    )

    tower_group_id: Optional[int] = Field(
        default=None,
        alias="TowerGroupID",
        gt=0,
    )

    tower_id: Optional[int] = Field(
        default=None,
        alias="TowerID",
        gt=0,
    )

    nutrient_tank_id: Optional[int] = Field(
        default=None,
        alias="NutrientTankID",
        gt=0,
    )

    sensor_name: Optional[str] = Field(
        default=None,
        alias="SensorName",
        min_length=1,
        max_length=150,
    )

    sensor_code: Optional[str] = Field(
        default=None,
        alias="SensorCode",
        min_length=1,
        max_length=100,
    )

    sensor_type: Optional[str] = Field(
        default=None,
        alias="SensorType",
        min_length=1,
        max_length=100,
    )

    measurement_parameter: Optional[str] = Field(
        default=None,
        alias="MeasurementParameter",
        min_length=1,
        max_length=100,
    )

    measurement_unit: Optional[str] = Field(
        default=None,
        alias="MeasurementUnit",
        max_length=50,
    )

    manufacturer: Optional[str] = Field(
        default=None,
        alias="Manufacturer",
        max_length=150,
    )

    model_number: Optional[str] = Field(
        default=None,
        alias="ModelNumber",
        max_length=100,
    )

    serial_number: Optional[str] = Field(
        default=None,
        alias="SerialNumber",
        max_length=150,
    )

    communication_interface: Optional[str] = Field(
        default=None,
        alias="CommunicationInterface",
        max_length=50,
    )

    modbus_address: Optional[int] = Field(
        default=None,
        alias="ModbusAddress",
        ge=1,
        le=247,
    )

    register_configuration: Optional[dict] = Field(
        default=None,
        alias="RegisterConfiguration",
    )

    calibration_date: Optional[date] = Field(
        default=None,
        alias="CalibrationDate",
    )

    next_calibration_date: Optional[date] = Field(
        default=None,
        alias="NextCalibrationDate",
    )

    installation_date: Optional[date] = Field(
        default=None,
        alias="InstallationDate",
    )

    @model_validator(mode="after")
    def validate_required_fields(self):

        required_fields = [
            "sensor_name",
            "sensor_code",
            "sensor_type",
            "measurement_parameter",
        ]

        for field_name in required_fields:
            if (
                field_name in self.model_fields_set
                and getattr(self, field_name) is None
            ):
                raise ValueError(
                    f"{field_name} cannot be null."
                )

        return self


class SensorStatusUpdate(BaseModel):
    """Request schema for changing sensor status."""

    status: SensorStatus = Field(
        alias="Status",
    )


class SensorResponse(BaseModel):
    """Public API response schema for sensors."""

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True,
    )

    sensor_id: int = Field(alias="SensorID")
    organisation_id: int = Field(alias="OrganisationID")
    device_id: int = Field(alias="DeviceID")

    farm_id: Optional[int] = Field(
        default=None,
        alias="FarmID",
    )

    tower_group_id: Optional[int] = Field(
        default=None,
        alias="TowerGroupID",
    )

    tower_id: Optional[int] = Field(
        default=None,
        alias="TowerID",
    )

    nutrient_tank_id: Optional[int] = Field(
        default=None,
        alias="NutrientTankID",
    )

    sensor_name: str = Field(alias="SensorName")
    sensor_code: str = Field(alias="SensorCode")
    sensor_type: str = Field(alias="SensorType")

    measurement_parameter: str = Field(
        alias="MeasurementParameter",
    )

    measurement_unit: Optional[str] = Field(
        default=None,
        alias="MeasurementUnit",
    )

    manufacturer: Optional[str] = Field(
        default=None,
        alias="Manufacturer",
    )

    model_number: Optional[str] = Field(
        default=None,
        alias="ModelNumber",
    )

    serial_number: Optional[str] = Field(
        default=None,
        alias="SerialNumber",
    )

    communication_interface: Optional[str] = Field(
        default=None,
        alias="CommunicationInterface",
    )

    modbus_address: Optional[int] = Field(
        default=None,
        alias="ModbusAddress",
    )

    register_configuration: Optional[dict] = Field(
        default=None,
        alias="RegisterConfiguration",
    )

    calibration_date: Optional[date] = Field(
        default=None,
        alias="CalibrationDate",
    )

    next_calibration_date: Optional[date] = Field(
        default=None,
        alias="NextCalibrationDate",
    )

    installation_date: Optional[date] = Field(
        default=None,
        alias="InstallationDate",
    )

    status: SensorStatus = Field(alias="Status")

    is_active: bool = Field(alias="IsActive")

    created_at: datetime = Field(alias="CreatedAt")
    updated_at: datetime = Field(alias="UpdatedAt")
