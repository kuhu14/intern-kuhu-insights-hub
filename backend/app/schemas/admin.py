from typing import Literal

from pydantic import BaseModel, ConfigDict


class StatusUpdate(BaseModel):
    """Body for PATCH /admin/users/{user_id}/status."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["active", "disabled"]
