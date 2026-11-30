
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------
# CREATE TOWER GROUP REQUEST
# --------------------------------------------------

class TowerGroupCreate(BaseModel):

    group_name: str = Field(min_length=2, max_length=150)
    group_code: str = Field(min_length=2, max_length=50)

    description: str | None = Field(default=None, max_length=500)

    crop_name: str | None = Field(default=None, max_length=150)
    crop_variety: str | None = Field(default=None, max_length=150)

    nutrient_tank_name: str | None = Field(default=None, max_length=150)

    nutrient_tank_capacity: Decimal | None = Field(
        default=None,
        gt=0,
    )

    nutrient_tank_capacity_unit: str | None = Field(
        default=None,
        max_length=20,
    )


# --------------------------------------------------
# UPDATE TOWER GROUP REQUEST
# --------------------------------------------------

class TowerGroupUpdate(BaseModel):

    group_name: str = Field(min_length=2, max_length=150)

    description: str | None = Field(default=None, max_length=500)

    crop_name: str | None = Field(default=None, max_length=150)
    crop_variety: str | None = Field(default=None, max_length=150)

    nutrient_tank_name: str | None = Field(default=None, max_length=150)

    nutrient_tank_capacity: Decimal | None = Field(
        default=None,
        gt=0,
    )

    nutrient_tank_capacity_unit: str | None = Field(
        default=None,
        max_length=20,
    )

    status: Literal[
        "active",
        "inactive",
        "maintenance",
    ]


# --------------------------------------------------
# TOWER GROUP RESPONSE
# --------------------------------------------------

class TowerGroupResponse(BaseModel):

    tower_group_id: int
    farm_id: int

    group_name: str
    group_code: str

    description: str | None = None

    crop_name: str | None = None
    crop_variety: str | None = None

    nutrient_tank_name: str | None = None
    nutrient_tank_capacity: Decimal | None = None
    nutrient_tank_capacity_unit: str | None = None

    status: str
    is_active: bool

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# DEACTIVATE RESPONSE
# --------------------------------------------------

class TowerGroupDeactivateResponse(BaseModel):

    message: str
    tower_group_id: int
    farm_id: int
