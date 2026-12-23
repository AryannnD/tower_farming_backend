
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


CommandStatus = Literal[
    "pending",
    "sent",
    "acknowledged",
    "completed",
    "failed",
    "expired",
    "cancelled",
]


class DeviceCommandCreate(BaseModel):
    """Request schema for sending a command to a device."""

    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
    )

    actuator_id: Optional[int] = Field(
        default=None,
        alias="ActuatorID",
        gt=0,
    )

    command_code: str = Field(
        alias="CommandCode",
        min_length=1,
        max_length=100,
    )

    idempotency_key: str = Field(
        alias="IdempotencyKey",
        min_length=1,
        max_length=150,
    )

    correlation_id: Optional[str] = Field(
        default=None,
        alias="CorrelationID",
        max_length=100,
    )

    command_type: str = Field(
        alias="CommandType",
        min_length=1,
        max_length=100,
    )

    command_payload: dict[str, Any] = Field(
        alias="CommandPayload",
    )

    maximum_retries: int = Field(
        default=3,
        alias="MaximumRetries",
        ge=0,
    )

    scheduled_at: Optional[datetime] = Field(
        default=None,
        alias="ScheduledAt",
    )

    expires_at: Optional[datetime] = Field(
        default=None,
        alias="ExpiresAt",
    )

    @field_validator(
        "command_code",
        "idempotency_key",
        "command_type",
        mode="before",
    )
    @classmethod
    def validate_non_empty_strings(cls, value):
        if isinstance(value, str):
            value = value.strip()

            if not value:
                raise ValueError("This field cannot be empty.")

        return value

    @field_validator("correlation_id", mode="before")
    @classmethod
    def validate_correlation_id(cls, value):
        if isinstance(value, str):
            value = value.strip() or None

        return value

    @field_validator("scheduled_at", "expires_at")
    @classmethod
    def validate_timezone_aware_datetime(cls, value):
        if value is not None and (
            value.tzinfo is None or value.utcoffset() is None
        ):
            raise ValueError(
                "Datetime must include a timezone, preferably UTC."
            )

        return value


class DeviceCommandResponse(BaseModel):
    """Public response schema for device commands."""

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True,
    )

    device_command_id: int = Field(alias="DeviceCommandID")
    organisation_id: int = Field(alias="OrganisationID")
    device_id: int = Field(alias="DeviceID")

    actuator_id: Optional[int] = Field(
        default=None,
        alias="ActuatorID",
    )

    requested_by_user_id: Optional[int] = Field(
        default=None,
        alias="RequestedByUserID",
    )

    automation_rule_id: Optional[int] = Field(
        default=None,
        alias="AutomationRuleID",
    )

    command_code: str = Field(alias="CommandCode")
    idempotency_key: str = Field(alias="IdempotencyKey")

    correlation_id: Optional[str] = Field(
        default=None,
        alias="CorrelationID",
    )

    command_type: str = Field(alias="CommandType")
    command_payload: str = Field(alias="CommandPayload")

    status: CommandStatus = Field(alias="Status")

    retry_count: int = Field(alias="RetryCount")
    maximum_retries: int = Field(alias="MaximumRetries")

    requested_at: datetime = Field(alias="RequestedAt")
    scheduled_at: Optional[datetime] = Field(
        default=None,
        alias="ScheduledAt",
    )

    sent_at: Optional[datetime] = Field(
        default=None,
        alias="SentAt",
    )

    acknowledged_at: Optional[datetime] = Field(
        default=None,
        alias="AcknowledgedAt",
    )

    completed_at: Optional[datetime] = Field(
        default=None,
        alias="CompletedAt",
    )

    expires_at: Optional[datetime] = Field(
        default=None,
        alias="ExpiresAt",
    )

    device_response: Optional[str] = Field(
        default=None,
        alias="DeviceResponse",
    )

    error_message: Optional[str] = Field(
        default=None,
        alias="ErrorMessage",
    )

    created_at: datetime = Field(alias="CreatedAt")
    updated_at: datetime = Field(alias="UpdatedAt")


class DeviceCommandListResponse(BaseModel):
    """Response schema for listing device commands."""

    total_returned: int
    limit: int
    offset: int

    commands: list[DeviceCommandResponse]
