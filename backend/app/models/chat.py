"""Chat conversations and their messages (what the UI shows as history)."""
from datetime import datetime

from sqlalchemy import JSON, Column, Text
from sqlmodel import Field, SQLModel

from app.models.user import utc_now


class Conversation(SQLModel, table=True):
    __tablename__ = "conversations"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    title: str = Field(default="New chat", max_length=120)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ChatMessage(SQLModel, table=True):
    __tablename__ = "chat_messages"

    id: int | None = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversations.id", index=True, ondelete="CASCADE")
    role: str = Field(max_length=10)                     # "user" | "assistant"
    content: str = Field(sa_column=Column(Text, nullable=False))
    agent: str | None = Field(default=None, max_length=20)   # which specialist answered
    tools: list = Field(default_factory=list, sa_column=Column(JSON))   # tools it used
    created_at: datetime = Field(default_factory=utc_now)
