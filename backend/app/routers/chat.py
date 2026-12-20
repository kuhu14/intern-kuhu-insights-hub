from collections.abc import AsyncIterator, Iterator
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Path, status
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.db.session import readonly_engine
from app.dependencies import (
    get_chat_log_repository,
    get_doc_searcher,
    get_sales_service,
    require_permission,
)
from app.errors import NotFoundError
from app.llm.client import LLMClient, get_llm_client
from app.repositories.chat_log_repository import ChatLogRepository
from app.repositories.sales_repository import DataScope
from app.repositories.user_repository import UserRecord
from app.schemas.chat import ChatRequest, FeedbackOut, FeedbackRequest
from app.schemas.errors import AUTH_ERROR_RESPONSES, ERROR_RESPONSES
from app.services.chat_service import ChatService
from app.services.chat_tools import ChatTools
from app.services.doc_tool import DocSearcher
from app.services.sales_service import SalesService
from app.services.sql_tool import SqlTool

# Needs a login (401) and the use_ai_chat permission (403 for viewers).
router = APIRouter(
    prefix="/chat",
    tags=["chat"],
    responses={422: ERROR_RESPONSES[422], **AUTH_ERROR_RESPONSES},
)

ChatUser = Annotated[UserRecord, Depends(require_permission("use_ai_chat"))]
LLMDep = Annotated[LLMClient, Depends(get_llm_client)]
# The same scoped service as /sales: the chat tools see only the user's data.
SalesDep = Annotated[SalesService, Depends(get_sales_service)]
ChatLogDep = Annotated[ChatLogRepository, Depends(get_chat_log_repository)]
DocsDep = Annotated[DocSearcher, Depends(get_doc_searcher)]

RATINGS = {"up": 1, "down": -1}  # how chat_log.feedback stores them


def make_tools(
    sales: SalesService, user: UserRecord, docs: DocSearcher | None = None
) -> ChatTools:
    """The chat tools for one question, all limited to the user's scope.

    run_sql logs in as readonly_app (migration 0007) and counts this question's
    failed tries, so a new SqlTool is made for every request. search_docs reads
    the documents, which are the same for everyone (Week 10).
    """
    scope = DataScope(region=user.region_scope, brand=user.brand_scope)
    return ChatTools(
        sales,
        user.region_scope,
        user.brand_scope,
        sql=SqlTool(scope, readonly_engine),
        docs=docs,
    )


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
    "/warmup",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Load the model before the first question",
)
def warm_up(
    user: ChatUser, llm: LLMDep, sales: SalesDep, background: BackgroundTasks
) -> None:
    """Called when the chat page opens. Answers at once; the model loads after."""
    tools = make_tools(sales, user)
    background.add_task(ChatService(llm, user, tools).warm_up)


@router.post(
    "",
    response_class=StreamingResponse,
    summary="Chat with the assistant (streamed as Server-Sent Events)",
    responses={
        200: {
            "content": {"text/event-stream": {}},
            "description": "SSE events: token (a piece of the reply), tool "
            "(a tool was used), sql_result (a query ran) and doc_result "
            "(documents were searched), then done (token "
            "counts, time and the chat_id to rate) or error",
        }
    },
)
async def chat(
    body: ChatRequest,
    user: ChatUser,
    llm: LLMDep,
    sales: SalesDep,
    chat_log: ChatLogDep,
    docs: DocsDep,
) -> StreamingResponse:
    """Send the conversation so far; the reply streams back token by token.

    The model may call run_sql, which sees only the user's own data, and
    search_docs, which finds passages in the policy and product documents.
    Each answered question is recorded in chat_log; done carries its chat_id.
    """
    tools = make_tools(sales, user, docs)
    service = ChatService(llm, user, tools, chat_log)
    return StreamingResponse(
        events_in_thread(service.stream(body.messages)),
        media_type="text/event-stream",
        # Stop proxies and browsers from holding the stream back.
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post(
    "/{chat_id}/feedback",
    response_model=FeedbackOut,
    summary="Rate an answer: thumbs up or down",
    responses={404: ERROR_RESPONSES[404]},
)
def rate_answer(
    chat_id: Annotated[int, Path(ge=1)],
    body: FeedbackRequest,
    user: ChatUser,
    chat_log: ChatLogDep,
) -> FeedbackOut:
    """chat_id comes from the done event. Rating again changes the rating.

    Only the user who asked can rate an answer: anyone else gets 404, the same
    as for an answer that does not exist, so ids of other users' questions
    cannot be found out.
    """
    if not chat_log.set_feedback(chat_id, user.user_id, RATINGS[body.rating]):
        raise NotFoundError("CHAT_NOT_FOUND", f"You have no answer {chat_id}.")
    return FeedbackOut(chat_id=chat_id, rating=body.rating)
