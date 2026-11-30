
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------
# CREATE FARM REQUEST
# --------------------------------------------------

class FarmCreate(BaseModel):

    farm_name: str = Field(min_length=2, max_length=200)
    farm_code: str = Field(min_length=2, max_length=50)

    description: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, max_length=500)

    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)

    country: str = Field(default="India", max_length=100)
    pincode: str | None = Field(default=None, max_length=15)

    latitude: Decimal | None = None
    longitude: Decimal | None = None

    total_area: Decimal | None = Field(default=None, gt=0)
    area_unit: str | None = Field(default=None, max_length=20)

    farming_type: str | None = Field(default=None, max_length=50)

    time_zone: str = Field(default="Asia/Kolkata", max_length=100)


# --------------------------------------------------
# UPDATE FARM REQUEST
# --------------------------------------------------

class FarmUpdate(BaseModel):

    farm_name: str = Field(min_length=2, max_length=200)

    description: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, max_length=500)

    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)

    country: str = Field(default="India", max_length=100)
    pincode: str | None = Field(default=None, max_length=15)

    latitude: Decimal | None = None
    longitude: Decimal | None = None

    total_area: Decimal | None = Field(default=None, gt=0)
    area_unit: str | None = Field(default=None, max_length=20)

    farming_type: str | None = Field(default=None, max_length=50)

    time_zone: str = Field(default="Asia/Kolkata", max_length=100)


# --------------------------------------------------
# FARM RESPONSE
# --------------------------------------------------

class FarmResponse(BaseModel):

    farm_id: int
    organisation_id: int

    farm_name: str
    farm_code: str

    description: str | None = None
    address: str | None = None

    city: str | None = None
    state: str | None = None

    country: str
    pincode: str | None = None

    latitude: Decimal | None = None
    longitude: Decimal | None = None

    total_area: Decimal | None = None
    area_unit: str | None = None

    farming_type: str | None = None
    time_zone: str

    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# FARM DEACTIVATION RESPONSE
# --------------------------------------------------

class FarmDeactivateResponse(BaseModel):

    message: str
    farm_id: int
    organisation_id: int
