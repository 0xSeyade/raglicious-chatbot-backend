from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, field_validator


class SendMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10_000)
    conversation_id: UUID | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message cannot contain only whitespace")

        return value


class SendMessageResponse(BaseModel):
    conversation_id: UUID
    response: str


class MessageResponse(BaseModel):
    role: str
    content: str


class ConversationHistoryResponse(BaseModel):
    conversation_id: UUID
    messages: list[MessageResponse]
