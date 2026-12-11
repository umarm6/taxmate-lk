"""Chat (graph + SSE), tools security, knowledge base search."""
import json
from datetime import date

import pytest
from sqlmodel import Session

from app.ai.knowledge import KnowledgeBase, get_knowledge_base
from app.ai.llm import get_model_factory
from app.ai.tools import build_tools
from app.api.income import get_today
from app.config import settings
from app.db import get_session_factory
from app.main import app
from tests.fakes import fake_embed, fake_model_factory


@pytest.fixture
def fake_ai(client):
    kb = KnowledgeBase(fake_embed)
    app.dependency_overrides[get_model_factory] = lambda: fake_model_factory
    app.dependency_overrides[get_knowledge_base] = lambda: kb
    app.dependency_overrides[get_today] = lambda: date(2026, 12, 10)
    return kb


def stream(client, headers, conv_id, text) -> list[dict]:
    """Send a chat message and parse the Server-Sent Events into a list of dicts."""
    r = client.post(
        f"/api/chat/conversations/{conv_id}/stream", json={"content": text}, headers=headers)
    assert r.status_code == 200 and r.headers["content-type"].startswith(
        "text/event-stream")
    return [json.loads(line[6:]) for line in r.text.splitlines() if line.startswith("data: ")]


def new_conversation(client, headers) -> int:
    return client.post("/api/chat/conversations", headers=headers).json()["id"]


# ─── Knowledge base ──────────────────────────────────────────────────

def test_knowledge_base_finds_relevant_chunk():
    kb = KnowledgeBase(fake_embed)
    top = kb.search("When is the annual return due", k=1)[0]
    assert top["source"] == "filing_and_payments.md" and top["section"] == "Annual return"


# ─── Chat ────────────────────────────────────────────────────────────

def test_rules_question_streams_route_tool_tokens_done(client, make_user, fake_ai):
    h = make_user()
    conv = new_conversation(client, h)
    events = stream(client, h, conv, "When is the annual return due?")
    types = [e["type"] for e in events]

    assert events[0] == {"type": "route", "agent": "rules"}
    assert {"type": "tool", "name": "search_tax_rules"} in events
    # streamed word by word
    assert types.count("token") > 1
    assert types[-1] == "done"
    answer = "".join(e["text"] for e in events if e["type"] == "token")
    assert "30 November" in answer
    # what was saved = what was streamed
    assert events[-1]["message"]["content"] == answer

    history = client.get(
        f"/api/chat/conversations/{conv}/messages", headers=h).json()
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert history[1]["agent"] == "rules" and history[1]["tools"] == [
        "search_tax_rules"]
    # First message becomes the conversation title
    assert client.get("/api/chat/conversations",
                      headers=h).json()[0]["title"].startswith("When is")


def test_bookkeeper_saves_income_for_the_logged_in_user_only(client, make_user, fake_ai):
    kasun, nimali = make_user(
        "kasun@example.com"), make_user("nimali@example.com")
    events = stream(client, kasun, new_conversation(
        client, kasun), "yes, save the £1,900 payment")
    assert {"type": "tool", "name": "record_income"} in events

    kasun_rows = client.get("/api/income", headers=kasun).json()["items"]
    assert len(kasun_rows) == 1 and kasun_rows[0]["source"] == "chat"
    assert client.get("/api/income", headers=nimali).json()["total"] == 0


def test_cannot_use_someone_elses_conversation(client, make_user, fake_ai):
    kasun, nimali = make_user(
        "kasun@example.com"), make_user("nimali@example.com")
    conv = new_conversation(client, kasun)
    r = client.post(
        f"/api/chat/conversations/{conv}/stream", json={"content": "hi"}, headers=nimali)
    assert r.status_code == 404
    assert client.get(
        f"/api/chat/conversations/{conv}/messages", headers=nimali).status_code == 404


def test_no_api_key_gives_clear_503(client, make_user, monkeypatch):
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    h = make_user()
    conv = new_conversation(client, h)
    r = client.post(
        f"/api/chat/conversations/{conv}/stream", json={"content": "hi"}, headers=h)
    assert r.status_code == 503 and "OPENROUTER_API_KEY" in r.json()["detail"]


# ─── Tools are bound to one user ─────────────────────────────────────

def test_tools_only_touch_their_own_users_data(client, make_user):
    make_user("kasun@example.com"), make_user("nimali@example.com")
    factory = app.dependency_overrides[get_session_factory]()
    kb = KnowledgeBase(fake_embed)
    kasun_tools = {t.name: t for t in build_tools(
        1, factory, kb, date(2026, 12, 10))["bookkeeper"]}
    nimali_tools = {t.name: t for t in build_tools(
        2, factory, kb, date(2026, 12, 10))["bookkeeper"]}

    saved = kasun_tools["record_income"].invoke(
        {"received_on": "2026-06-01", "client": "Acme", "amount": 1000, "currency": "USD"})
    assert saved["saved"] and saved["amount_lkr"] == 300_000
    assert kasun_tools["get_my_year_summary"].invoke(
        {})["total_lkr"] == 300_000
    assert nimali_tools["get_my_year_summary"].invoke({})["total_lkr"] == 0
    # No tool accepts a user id — the model can't ask for someone else's data
    assert all("user" not in arg for t in kasun_tools.values()
               for arg in t.args)


def test_tool_validation_errors_go_back_to_the_model(client, make_user):
    make_user()
    factory = app.dependency_overrides[get_session_factory]()
    tools = {t.name: t for t in build_tools(
        1, factory, KnowledgeBase(fake_embed), date.today())["bookkeeper"]}
    bad = tools["record_income"].invoke({"received_on": "2026-06-01", "client": "X",
                                         "amount": 10, "currency": "XYZ"})
    assert bad["saved"] is False and "currency" in bad["error"].lower()


def test_models_cap_max_tokens(monkeypatch):
    from app.ai import llm
    from app.config import settings
    monkeypatch.setattr(settings, "openrouter_api_key", "sk-test")
    assert llm.openrouter_model(
        "vision").max_tokens == settings.model_max_tokens


def test_credit_error_is_explained():
    from app.ai.llm import friendly_ai_error
    err = Exception(
        "Error code: 402 - This request requires more credits, or fewer max_tokens.")
    assert "OpenRouter credit" in friendly_ai_error(err)


def test_detect_language():
    from app.ai.graph import detect_language, language_reminder
    from langchain_core.messages import AIMessage, HumanMessage
    assert detect_language("මට බදු කීයද ගෙවන්න ඕන?") == "Sinhala"
    assert detect_language("நான் எவ்வளவு வரி செலுத்த வேண்டும்?") == "Tamil"
    assert detect_language("How much tax do I pay?") is None
    # mixed with English words
    assert detect_language("මගේ income $2000 නම් tax කීයද?") == "Sinhala"
    assert detect_language("Rs. 4,000,000") is None
    # Only the LAST human message counts
    msgs = [HumanMessage("මට බදු කීයද?"), AIMessage(
        "..."), HumanMessage("thanks, in English please")]
    assert language_reminder(msgs) == []
    assert "Sinhala" in language_reminder(msgs[:1])[0].content


def test_sinhala_message_adds_language_reminder(client, make_user, fake_ai, monkeypatch):
    """The specialist receives a final 'reply in Sinhala' instruction."""
    seen = []
    from tests.fakes import FakeChatModel
    original = FakeChatModel._stream

    def spy(self, messages, *a, **kw):
        seen.append(messages[-1].content)
        return original(self, messages, *a, **kw)
    monkeypatch.setattr(FakeChatModel, "_stream", spy)
    h = make_user()
    events = stream(client, h, new_conversation(
        client, h), "වාර්ෂික ලිපිගොනුව කවදාද?")
    assert events[-1]["type"] == "done"
    assert any("Sinhala" in str(s) for s in seen)
