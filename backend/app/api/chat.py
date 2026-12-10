"""Chat endpoints: conversations, history, and the streaming reply."""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.ai.knowledge import KnowledgeBase, get_knowledge_base
from app.ai.llm import ModelFactory, get_model_factory
from app.api.income import Today
from app.auth.deps import CurrentUser
from app.chat import service
from app.db import SessionDep, SessionFactory, get_session_factory
from app.models.chat import Conversation

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ConversationRead(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime


class MessageRead(BaseModel):
    id: int
    role: str
    content: str
    agent: str | None
    tools: list[str]
    created_at: datetime


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


def owned_conversation(conversation_id: int, user: CurrentUser, session: SessionDep) -> Conversation:
    conv = service.get_conversation(session, user.id, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


OwnedConversation = Annotated[Conversation, Depends(owned_conversation)]


@router.get("/conversations", response_model=list[ConversationRead])
def list_conversations(user: CurrentUser, session: SessionDep):
    return service.list_conversations(session, user.id)


@router.post("/conversations", response_model=ConversationRead, status_code=status.HTTP_201_CREATED)
def create_conversation(user: CurrentUser, session: SessionDep):
    return service.create_conversation(session, user.id)


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageRead])
def get_messages(conv: OwnedConversation, session: SessionDep):
    return service.list_messages(session, conv.id)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conv: OwnedConversation, session: SessionDep):
    service.delete_conversation(session, conv)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/conversations/{conversation_id}/stream")
def stream_message(
    body: MessageCreate,
    conv: OwnedConversation,
    user: CurrentUser,
    today: Today,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
    model_factory: Annotated[ModelFactory, Depends(get_model_factory)],
    kb: Annotated[KnowledgeBase, Depends(get_knowledge_base)],
):
    """Send a message; the reply streams back as Server-Sent Events (text/event-stream)."""
    events = service.stream_reply(
        conversation_id=conv.id, user_id=user.id, content=body.content,
        session_factory=session_factory, model_factory=model_factory, kb=kb, today=today)
    return StreamingResponse(events, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
