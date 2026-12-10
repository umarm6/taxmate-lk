"""Fake AI pieces so tests run offline, fast and free.

FakeChatModel is a real LangChain chat model (subclass of BaseChatModel) whose
answers follow simple scripted rules. It supports bind_tools, structured output
and token streaming — enough to exercise the whole graph and SSE pipeline.
"""
import hashlib
import json
import math
import re
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_core.runnables import RunnableLambda


def _last_human(messages) -> str:
    text = next(str(m.content) for m in reversed(messages) if isinstance(m, HumanMessage))
    return text.split("HUMAN:")[-1].lower()          # router sees a transcript


class FakeChatModel(BaseChatModel):
    tool_names: list[str] = []

    @property
    def _llm_type(self) -> str:
        return "fake"

    def bind_tools(self, tools, **kwargs):
        return self.model_copy(update={"tool_names": [t.name for t in tools]})

    def with_structured_output(self, schema, **kwargs):
        def answer(messages):
            q = _last_human(messages)
            if schema.__name__ == "Route":
                if any(w in q for w in ["save", "earned", "my income", "yes"]):
                    return schema(agent="bookkeeper", reason="fake")
                if any(w in q for w in ["tax on", "how much tax", "convert"]):
                    return schema(agent="calculator", reason="fake")
                return schema(agent="rules", reason="fake")
            raise ValueError(f"No fake for {schema.__name__}")
        return RunnableLambda(answer)

    def _reply(self, messages) -> AIMessage:
        q = _last_human(messages)
        last_h = max(i for i, m in enumerate(messages) if isinstance(m, HumanMessage))
        results = [m for m in messages[last_h:] if isinstance(m, ToolMessage)]
        if not results:
            call = None
            if "search_tax_rules" in self.tool_names:
                call = ("search_tax_rules", {"query": q})
            elif "estimate_tax" in self.tool_names:
                call = ("estimate_tax", {"foreign_income_lkr": 3_600_000})
            elif "record_income" in self.tool_names and "save" in q:
                call = ("record_income", {"received_on": "2026-11-25", "client": "Northwind",
                                          "amount": 1900, "currency": "GBP"})
            elif "get_my_year_summary" in self.tool_names:
                call = ("get_my_year_summary", {})
            if call:
                return AIMessage(content="", tool_calls=[{"name": call[0], "args": call[1], "id": "call_1"}])
        return AIMessage(content="Answer based on: " + " | ".join(str(r.content)[:600] for r in results))

    def _generate(self, messages, stop=None, run_manager=None, **kwargs: Any) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=self._reply(messages))])

    def _stream(self, messages, stop=None, run_manager=None, **kwargs: Any):
        msg = self._reply(messages)
        if msg.tool_calls:
            c = msg.tool_calls[0]
            yield ChatGenerationChunk(message=AIMessageChunk(content="", tool_call_chunks=[
                {"name": c["name"], "args": json.dumps(c["args"]), "id": c["id"], "index": 0}]))
            return
        for word in re.findall(r"\S+\s*", msg.content):        # stream word by word
            yield ChatGenerationChunk(message=AIMessageChunk(content=word))   # LangChain reports each token


def fake_model_factory(kind="chat"):
    return FakeChatModel()


def fake_embed(texts: list[str]) -> list[list[float]]:
    """Bag-of-words vectors: texts sharing words point in similar directions."""
    out = []
    for t in texts:
        v = [0.0] * 128
        for w in re.findall(r"[a-z]+", t.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 128] += 1
        n = math.sqrt(sum(x * x for x in v)) or 1
        out.append([x / n for x in v])
    return out
