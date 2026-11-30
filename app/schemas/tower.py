
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


# --------------------------------------------------
# CREATE TOWER REQUEST
# --------------------------------------------------

class TowerCreate(BaseModel):

    tower_group_id: int | None = Field(default=None, gt=0)

    tower_name: str = Field(min_length=2, max_length=150)
    tower_code: str = Field(min_length=2, max_length=50)

    tower_type: str = Field(min_length=2, max_length=50)

    growing_system: str | None = Field(default=None, max_length=100)
    manufacturer: str | None = Field(default=None, max_length=150)
    model_number: str | None = Field(default=None, max_length=100)

    total_planting_sites: int = Field(default=0, ge=0)
    active_planting_sites: int = Field(default=0, ge=0)

    height: Decimal | None = Field(default=None, gt=0)
    height_unit: str | None = Field(default=None, max_length=20)

    installation_date: date | None = None
    commissioning_date: date | None = None

    status: Literal[
    "planned",
    "installation",
    "operational",
    "maintenance",
    "inactive"
    ] = "planned"

    @model_validator(mode="after")
    def validate_planting_sites(self):
        if self.active_planting_sites > self.total_planting_sites:
            raise ValueError(
                "Active planting sites cannot exceed total planting sites."
            )

        if (
            self.installation_date
            and self.commissioning_date
            and self.commissioning_date < self.installation_date
        ):
            raise ValueError(
                "Commissioning date cannot be before installation date."
            )

        return self


# --------------------------------------------------
# UPDATE TOWER REQUEST
# --------------------------------------------------

class TowerUpdate(BaseModel):

    tower_group_id: int | None = Field(default=None, gt=0)

    tower_name: str = Field(min_length=2, max_length=150)
    tower_type: str = Field(min_length=2, max_length=50)

    growing_system: str | None = Field(default=None, max_length=100)
    manufacturer: str | None = Field(default=None, max_length=150)
    model_number: str | None = Field(default=None, max_length=100)

    total_planting_sites: int = Field(ge=0)
    active_planting_sites: int = Field(ge=0)

    height: Decimal | None = Field(default=None, gt=0)
    height_unit: str | None = Field(default=None, max_length=20)

    installation_date: date | None = None
    commissioning_date: date | None = None

    status: Literal[
    "planned",
    "installation",
    "operational",
    "maintenance",
    "inactive"
    ]

    @model_validator(mode="after")
    def validate_planting_sites(self):
        if self.active_planting_sites > self.total_planting_sites:
            raise ValueError(
                "Active planting sites cannot exceed total planting sites."
            )

        if (
            self.installation_date
            and self.commissioning_date
            and self.commissioning_date < self.installation_date
        ):
            raise ValueError(
                "Commissioning date cannot be before installation date."
            )

        return self


# --------------------------------------------------
# TOWER RESPONSE
# --------------------------------------------------

class TowerResponse(BaseModel):

    tower_id: int
    farm_id: int
    tower_group_id: int | None = None

    tower_name: str
    tower_code: str
    tower_type: str

    growing_system: str | None = None
    manufacturer: str | None = None
    model_number: str | None = None

    total_planting_sites: int
    active_planting_sites: int

    height: Decimal | None = None
    height_unit: str | None = None

    installation_date: date | None = None
    commissioning_date: date | None = None

    status: str
    is_active: bool

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# TOWER DEACTIVATE RESPONSE
# --------------------------------------------------

class TowerDeactivateResponse(BaseModel):

    message: str
    tower_id: int
    farm_id: int
