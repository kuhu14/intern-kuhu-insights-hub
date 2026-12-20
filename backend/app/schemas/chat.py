from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MAX_MESSAGES = 20
MAX_MESSAGE_CHARS = 4000


class ChatMessage(BaseModel):
    """One earlier turn of the conversation, or the new question.

    Only "user" and "assistant": the system prompt is added by the server, so a
    client cannot send its own rules.
    """

    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)

    @field_validator("content")
    @classmethod
    def not_blank(cls, content: str) -> str:
        if not content.strip():
            raise ValueError("must not be empty")
        return content


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: list[ChatMessage] = Field(
        min_length=1,
        max_length=MAX_MESSAGES,
        description="The conversation so far, oldest first, ending with the "
        "user's new question.",
    )

    @model_validator(mode="after")
    def ends_with_user(self) -> "ChatRequest":
        if self.messages[-1].role != "user":
            raise ValueError("the last message must be from the user")
        return self


Rating = Literal["up", "down"]


class FeedbackRequest(BaseModel):
    """Body for POST /chat/{chat_id}/feedback: the user's thumbs up or down."""

    model_config = ConfigDict(extra="forbid")

    rating: Rating


class FeedbackOut(BaseModel):
    chat_id: int
    rating: Rating
