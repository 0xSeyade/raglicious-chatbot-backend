from typing import Annotated
from fastapi import APIRouter, Depends, Request
from uuid import UUID

from app.api.dependencies import get_chat_service
from app.api.v1.chat.schemas import (
    SendMessageRequest,
    SendMessageResponse,
    ConversationHistoryResponse,
    MessageResponse,
)
from app.application.chat.services import ChatService

from app.core.rate_limiter import limiter

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=SendMessageResponse)
@limiter.limit("10/minute")
async def send_message(
    payload: SendMessageRequest,
    request: Request,
    chat_service: Annotated[
        ChatService,
        Depends(get_chat_service),
    ],
) -> SendMessageResponse:
    result = await chat_service.send_message(
        message=payload.message,
        conversation_id=payload.conversation_id,
    )
    return SendMessageResponse(
        conversation_id=result.conversation_id,
        response=result.response,
    )


@router.get(
    "/{conversation_id}/messages",
    response_model=ConversationHistoryResponse,
)
@limiter.limit("60/minute")
async def get_conversation_messages(
    request: Request,
    conversation_id: UUID,
    chat_service: Annotated[
        ChatService,
        Depends(get_chat_service),
    ],
) -> ConversationHistoryResponse:
    messages = await chat_service.get_conversation_messages(conversation_id)

    return ConversationHistoryResponse(
        conversation_id=conversation_id,
        messages=[
            MessageResponse(
                role=message.role.value,
                content=message.content,
            )
            for message in messages
        ],
    )
