from collections.abc import AsyncIterator, Iterator
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.dependencies import require_permission
from app.llm.client import LLMClient, get_llm_client
from app.repositories.user_repository import UserRecord
from app.schemas.chat import ChatRequest
from app.schemas.errors import AUTH_ERROR_RESPONSES, ERROR_RESPONSES
from app.services.chat_service import ChatService

# Needs a login (401) and the use_ai_chat permission (403 for viewers).
router = APIRouter(
    prefix="/chat",
    tags=["chat"],
    responses={422: ERROR_RESPONSES[422], **AUTH_ERROR_RESPONSES},
)

ChatUser = Annotated[UserRecord, Depends(require_permission("use_ai_chat"))]
LLMDep = Annotated[LLMClient, Depends(get_llm_client)]


async def events_in_thread(events: Iterator[str]) -> AsyncIterator[str]:
    """Run the blocking model stream in a worker thread, one event at a time.

    When the client disconnects (the user pressed Stop), Starlette cancels this
    generator. The finally block then closes the model stream, so the model
    stops writing a reply nobody will read.
    """
    try:
        while True:
            event = await run_in_threadpool(next, events, None)
            if event is None:
                return
            yield event
    finally:
        events.close()


@router.post(
    "",
    response_class=StreamingResponse,
    summary="Chat with the assistant (streamed as Server-Sent Events)",
    responses={
        200: {
            "content": {"text/event-stream": {}},
            "description": "SSE events: token (a piece of the reply), then "
            "done (token counts and time) or error",
        }
    },
)
async def chat(body: ChatRequest, user: ChatUser, llm: LLMDep) -> StreamingResponse:
    """Send the conversation so far; the reply streams back token by token."""
    service = ChatService(llm, user)
    return StreamingResponse(
        events_in_thread(service.stream(body.messages)),
        media_type="text/event-stream",
        # Stop proxies and browsers from holding the stream back.
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
