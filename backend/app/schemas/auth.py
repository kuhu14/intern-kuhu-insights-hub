import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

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
    status: Literal["active", "disabled", "pending"] = Field(
        description="pending = registered on /register, waiting for an admin"
    )


class MeResponse(BaseModel):
    user: UserOut
    permissions: list[Permission] = Field(
        description="What the user's role allows, e.g. export_data"
    )


# A plain check, not full RFC 5322: one @, no spaces, and a dot in the domain.
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 12


class RegisterRequest(BaseModel):
    """Body for POST /auth/register. The role and scope are not the caller's to
    choose: every new account is a viewer, pending until an admin approves it."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^[A-Za-z0-9_]+$",
        description="Letters, digits and _; stored in lower case",
        examples=["new_analyst"],
    )
    full_name: str = Field(min_length=2, max_length=100, examples=["Asha Rao"])
    email: str = Field(max_length=255, examples=["asha.rao@example.com"])
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)

    # Spaces around the name fields are dropped; the password is kept exactly.
    @field_validator("username", "full_name", "email", mode="before")
    @classmethod
    def strip(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("username", "email")
    @classmethod
    def lower_case(cls, value: str) -> str:
        return value.lower()

    @field_validator("email")
    @classmethod
    def looks_like_email(cls, value: str) -> str:
        if not EMAIL_PATTERN.match(value):
            raise ValueError("Enter an email address like name@example.com")
        return value

    @model_validator(mode="after")
    def password_is_not_the_username(self) -> "RegisterRequest":
        if self.username in self.password.lower():
            raise ValueError("The password must not contain the username")
        return self


class RegisterResponse(BaseModel):
    user: UserOut
    message: str = Field(examples=["Account created. An admin must approve it."])
