
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


# --------------------------------------------------
# ACTUATOR STATUS
# --------------------------------------------------

ActuatorStatus = Literal[
    "active",
    "inactive",
    "operating",
    "maintenance",
    "faulty",
]


# --------------------------------------------------
# ACTUATOR BASE SCHEMA
# --------------------------------------------------

class ActuatorBase(BaseModel):
    """Common actuator fields."""

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
    )

    actuator_name: str = Field(
        ...,
        alias="ActuatorName",
        min_length=1,
        max_length=150,
    )

    actuator_code: str = Field(
        ...,
        alias="ActuatorCode",
        min_length=1,
        max_length=100,
    )

    actuator_type: str = Field(
        ...,
        alias="ActuatorType",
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

    control_interface: Optional[str] = Field(
        default=None,
        alias="ControlInterface",
        max_length=50,
    )

    communication_protocol: Optional[str] = Field(
        default=None,
        alias="CommunicationProtocol",
        max_length=50,
    )

    rated_voltage: Optional[Decimal] = Field(
        default=None,
        alias="RatedVoltage",
        gt=0,
    )

    rated_power: Optional[Decimal] = Field(
        default=None,
        alias="RatedPower",
        gt=0,
    )

    power_unit: Optional[str] = Field(
        default=None,
        alias="PowerUnit",
        max_length=20,
    )

    minimum_operating_value: Optional[Decimal] = Field(
        default=None,
        alias="MinimumOperatingValue",
    )

    maximum_operating_value: Optional[Decimal] = Field(
        default=None,
        alias="MaximumOperatingValue",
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

    @model_validator(mode="after")
    def validate_operating_values(self):

        minimum = self.minimum_operating_value
        maximum = self.maximum_operating_value

        if (
            minimum is not None
            and maximum is not None
            and minimum > maximum
        ):
            raise ValueError(
                "MinimumOperatingValue cannot exceed "
                "MaximumOperatingValue."
            )

        return self


# --------------------------------------------------
# CREATE ACTUATOR
# --------------------------------------------------

class ActuatorCreate(ActuatorBase):
    """Request schema for registering an actuator."""

    status: ActuatorStatus = Field(
        default="inactive",
        alias="Status",
    )


# --------------------------------------------------
# UPDATE ACTUATOR
# --------------------------------------------------

class ActuatorUpdate(BaseModel):
    """Request schema for updating actuator information."""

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

    actuator_name: Optional[str] = Field(
        default=None,
        alias="ActuatorName",
        min_length=1,
        max_length=150,
    )

    actuator_code: Optional[str] = Field(
        default=None,
        alias="ActuatorCode",
        min_length=1,
        max_length=100,
    )

    actuator_type: Optional[str] = Field(
        default=None,
        alias="ActuatorType",
        min_length=1,
        max_length=100,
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

    control_interface: Optional[str] = Field(
        default=None,
        alias="ControlInterface",
        max_length=50,
    )

    communication_protocol: Optional[str] = Field(
        default=None,
        alias="CommunicationProtocol",
        max_length=50,
    )

    rated_voltage: Optional[Decimal] = Field(
        default=None,
        alias="RatedVoltage",
        gt=0,
    )

    rated_power: Optional[Decimal] = Field(
        default=None,
        alias="RatedPower",
        gt=0,
    )

    power_unit: Optional[str] = Field(
        default=None,
        alias="PowerUnit",
        max_length=20,
    )

    minimum_operating_value: Optional[Decimal] = Field(
        default=None,
        alias="MinimumOperatingValue",
    )

    maximum_operating_value: Optional[Decimal] = Field(
        default=None,
        alias="MaximumOperatingValue",
    )

    installation_date: Optional[date] = Field(
        default=None,
        alias="InstallationDate",
    )

    @model_validator(mode="after")
    def validate_required_fields(self):

        required_fields = [
            "device_id",
            "actuator_name",
            "actuator_code",
            "actuator_type",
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

    @model_validator(mode="after")
    def validate_operating_values(self):

        minimum = self.minimum_operating_value
        maximum = self.maximum_operating_value

        if (
            minimum is not None
            and maximum is not None
            and minimum > maximum
        ):
            raise ValueError(
                "MinimumOperatingValue cannot exceed "
                "MaximumOperatingValue."
            )

        return self


# --------------------------------------------------
# UPDATE ACTUATOR STATUS
# --------------------------------------------------

class ActuatorStatusUpdate(BaseModel):
    """Request schema for changing actuator status."""

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
    )

    status: ActuatorStatus = Field(
        alias="Status",
    )


# --------------------------------------------------
# ACTUATOR RESPONSE
# --------------------------------------------------

class ActuatorResponse(BaseModel):
    """Public API response schema for actuators."""

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True,
    )

    actuator_id: int = Field(alias="ActuatorID")

    organisation_id: int = Field(
        alias="OrganisationID",
    )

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

    actuator_name: str = Field(alias="ActuatorName")

    actuator_code: str = Field(alias="ActuatorCode")

    actuator_type: str = Field(alias="ActuatorType")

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

    control_interface: Optional[str] = Field(
        default=None,
        alias="ControlInterface",
    )

    communication_protocol: Optional[str] = Field(
        default=None,
        alias="CommunicationProtocol",
    )

    rated_voltage: Optional[Decimal] = Field(
        default=None,
        alias="RatedVoltage",
    )

    rated_power: Optional[Decimal] = Field(
        default=None,
        alias="RatedPower",
    )

    power_unit: Optional[str] = Field(
        default=None,
        alias="PowerUnit",
    )

    minimum_operating_value: Optional[Decimal] = Field(
        default=None,
        alias="MinimumOperatingValue",
    )

    maximum_operating_value: Optional[Decimal] = Field(
        default=None,
        alias="MaximumOperatingValue",
    )

    status: ActuatorStatus = Field(alias="Status")

    last_activated_at: Optional[datetime] = Field(
        default=None,
        alias="LastActivatedAt",
    )

    installation_date: Optional[date] = Field(
        default=None,
        alias="InstallationDate",
    )

    is_active: bool = Field(alias="IsActive")

    created_at: datetime = Field(alias="CreatedAt")

    updated_at: datetime = Field(alias="UpdatedAt")
