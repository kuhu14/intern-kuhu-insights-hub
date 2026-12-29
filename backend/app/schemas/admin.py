from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.auth import Permission


class StatusUpdate(BaseModel):
    """Body for PATCH /admin/users/{user_id}/status."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["active", "disabled"]


class AccessUpdate(BaseModel):
    """Body for PATCH /admin/users/{user_id}/access. Send all three fields:
    null for a scope means every region (or every brand)."""

    model_config = ConfigDict(extra="forbid")

    role: str = Field(min_length=1, max_length=30, examples=["regional_manager"])
    region_scope: str | None = Field(examples=["North"])
    brand_scope: str | None = Field(examples=[None])


class RoleOption(BaseModel):
    role: str
    description: str
    permissions: list[Permission]


class AccessOptions(BaseModel):
    """What PATCH /admin/users/{user_id}/access accepts, from the database."""

    roles: list[RoleOption]
    regions: list[str]
    brands: list[str]
