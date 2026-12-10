from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Permission = Literal[
    "view_dashboard", "view_sales", "export_data", "use_ai_chat", "manage_users"
]


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=50, examples=["rm_north"])
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Seconds until the token expires (1800)")


class UserOut(BaseModel):
    """A user as the API shows it. There is deliberately no password field."""

    user_id: int
    username: str
    full_name: str
    email: str
    role: str
    region_scope: str | None = Field(description="null = every region")
    brand_scope: str | None = Field(description="null = every brand")
    status: Literal["active", "disabled"]


class MeResponse(BaseModel):
    user: UserOut
    permissions: list[Permission] = Field(
        description="What the user's role allows, e.g. export_data"
    )
