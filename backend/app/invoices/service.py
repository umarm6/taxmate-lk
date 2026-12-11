"""Conversations, message history, and the streaming reply.

How one chat turn works:
  1. Save the user's message.
  2. Load recent history from OUR database → LangChain messages.
  3. Run the LangGraph graph and stream events to the browser as they happen:
        {"type": "route", "agent": "rules"}        which specialist was picked
        {"type": "tool",  "name": "search_tax_rules"}  a tool started
        {"type": "token", "text": "The return is"}  a piece of the answer
        {"type": "done",  "message": {...}}         the saved assistant message
        {"type": "error", "detail": "..."}          something failed
  4. Save the assistant's final answer.
"""
import json
from collections.abc import Iterator
from datetime import date

from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, HumanMessage
from sqlmodel import Session, col, select

from app.ai.graph import AGENTS, build_graph
from app.ai.knowledge import KnowledgeBase
from app.ai.llm import ModelFactory, friendly_ai_error
from app.ai.tools import build_tools
from app.db import SessionFactory
from app.models.chat import ChatMessage, Conversation
from app.models.user import utc_now

# how many past messages the AI sees (keeps cost and latency down)
HISTORY_LIMIT = 20


# ─── Conversations ───────────────────────────────────────────────────

def list_conversations(session: Session, user_id: int) -> list[Conversation]:
    q = (select(Conversation).where(Conversation.user_id == user_id)
         .order_by(col(Conversation.updated_at).desc()))
    return list(session.exec(q))


def create_conversation(session: Session, user_id: int) -> Conversation:
    conv = Conversation(user_id=user_id)
    session.add(conv)
    session.commit()
    session.refresh(conv)
    return conv


def get_conversation(session: Session, user_id: int, conversation_id: int) -> Conversation | None:
    conv = session.get(Conversation, conversation_id)
    return conv if conv and conv.user_id == user_id else None


def list_messages(session: Session, conversation_id: int) -> list[ChatMessage]:
    q = (select(ChatMessage).where(ChatMessage.conversation_id == conversation_id)
         .order_by(col(ChatMessage.id)))
    return list(session.exec(q))


def delete_conversation(session: Session, conv: Conversation) -> None:
    session.delete(conv)
    session.commit()


def _to_langchain(messages: list[ChatMessage]) -> list[BaseMessage]:
    return [HumanMessage(content=m.content) if m.role == "user" else AIMessage(content=m.content)
            for m in messages[-HISTORY_LIMIT:]]


def _sse(event: dict) -> str:
    """Server-Sent Events format: a 'data:' line followed by a blank line."""
    return f"data: {json.dumps(event, ensure_ascii=False, default=str)}\n\n"


# ─── The streaming turn ──────────────────────────────────────────────

def stream_reply(*, conversation_id: int, user_id: int, content: str,
                 session_factory: SessionFactory, model_factory: ModelFactory,
                 kb: KnowledgeBase, today: date) -> Iterator[str]:
    """A generator of SSE strings. FastAPI sends each one to the browser immediately."""
    # 1. Save the user's message (+ use it as the title of a new conversation)
    with session_factory() as session:
        session.add(ChatMessage(conversation_id=conversation_id,
                    role="user", content=content))
        conv = session.get(Conversation, conversation_id)
        if conv.title == "New chat":
            conv.title = content[:60] + ("…" if len(content) > 60 else "")
        conv.updated_at = utc_now()
        session.add(conv)
        session.commit()
        history = _to_langchain(list_messages(session, conversation_id))

    # 2. Build tools for THIS user, and the graph
    tools = build_tools(user_id, session_factory, kb, today)
    graph = build_graph(model_factory, tools, today)

    route, tools_used, streamed, final_text = None, [], "", ""
    try:
        # stream_mode "updates" = after each node finishes; "messages" = token by token
        for mode, payload in graph.stream({"messages": history},
                                          stream_mode=["updates", "messages"]):
            if mode == "messages":
                chunk, meta = payload
                # Only stream text produced by the specialists (not the router's JSON)
                if (meta.get("langgraph_node") in AGENTS and isinstance(chunk, AIMessageChunk)
                        and isinstance(chunk.content, str) and chunk.content):
                    streamed += chunk.content
                    yield _sse({"type": "token", "text": chunk.content})
                continue

            for node, update in (payload or {}).items():
                if node == "router":
                    route = update["route"]
                    yield _sse({"type": "route", "agent": route})
                elif node in AGENTS:
                    msg = update["messages"][-1]
                    for call in msg.tool_calls or []:
                        tools_used.append(call["name"])
                        yield _sse({"type": "tool", "name": call["name"]})
                    if msg.tool_calls:
                        streamed = ""   # text before a tool call isn't the answer; start fresh
                    else:
                        final_text = msg.content if isinstance(
                            msg.content, str) else str(msg.content)
    except Exception as e:  # noqa: BLE001 — report any failure to the UI instead of a broken stream
        yield _sse({"type": "error", "detail": friendly_ai_error(e)})
        return

    # Models that don't stream tokens: send the whole answer at once
    if final_text and not streamed.strip():
        yield _sse({"type": "token", "text": final_text})

    # 3. Save the assistant's answer
    with session_factory() as session:
        saved = ChatMessage(conversation_id=conversation_id, role="assistant",
                            content=final_text or "(no answer)", agent=route, tools=tools_used)
        session.add(saved)
        session.commit()
        session.refresh(saved)
        yield _sse({"type": "done", "message": saved.model_dump()})
