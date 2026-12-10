"""The multi-agent LangGraph: a router in front of three specialists.

    START → router ─┬─▶ calculator ⇄ calculator_tools ─┐
                    ├─▶ rules      ⇄ rules_tools      ─┼─▶ END
                    └─▶ bookkeeper ⇄ bookkeeper_tools ─┘

Each specialist only gets its own ToolNode, so it can only run its own tools.
There is no checkpointer: chat history is stored in OUR database (app/chat) and
passed in as `messages` on every request.
"""
from datetime import date
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field

from app.ai import prompts
from app.ai.llm import ModelFactory
from app.tax.years import year_of

AgentName = Literal["calculator", "rules", "bookkeeper"]
AGENTS: tuple[str, ...] = ("calculator", "rules", "bookkeeper")


class Route(BaseModel):
    """Structured output for the router — it can ONLY return a valid agent name."""
    agent: AgentName = Field(description="Which specialist should answer")
    reason: str = Field(description="One short sentence")


class ChatState(MessagesState):
    route: str


def build_graph(model_factory: ModelFactory, tools: dict[str, list[BaseTool]], today: date):
    """Compile a graph for one request (tools are already bound to the current user)."""
    system_prompts = {
        "calculator": prompts.CALCULATOR,
        "rules": prompts.RULES,
        "bookkeeper": prompts.BOOKKEEPER.format(today=today.isoformat(), year=year_of(today)),
    }
    router_prompt = prompts.ROUTER.format(descriptions="\n".join(
        f'- "{name}": {desc}' for name, desc in prompts.AGENT_DESCRIPTIONS.items()))

    def router(state: ChatState) -> dict:
        # Show the last few turns, so short replies like "yes, save it" route correctly
        recent = [m for m in state["messages"] if m.type in ("human", "ai") and m.content][-4:]
        transcript = "\n".join(f"{m.type.upper()}: {str(m.content)[:400]}" for m in recent)
        decision = model_factory("chat").with_structured_output(Route).invoke([
            SystemMessage(content=router_prompt),
            HumanMessage(content=f"Conversation so far:\n{transcript}\n\nRoute the LAST human message."),
        ])
        return {"route": decision.agent}

    def make_agent(name: str):
        def agent(state: ChatState) -> dict:
            llm = model_factory("chat").bind_tools(tools[name])
            reply = llm.invoke([SystemMessage(content=system_prompts[name])] + state["messages"])
            return {"messages": [reply]}
        return agent

    graph = StateGraph(ChatState)
    graph.add_node("router", router)
    graph.add_edge(START, "router")
    graph.add_conditional_edges("router", lambda s: s["route"], {n: n for n in AGENTS})
    for name in AGENTS:
        graph.add_node(name, make_agent(name))
        graph.add_node(f"{name}_tools", ToolNode(tools[name]))
        graph.add_conditional_edges(name, tools_condition, {"tools": f"{name}_tools", END: END})
        graph.add_edge(f"{name}_tools", name)            # after tools, back to the same agent
    return graph.compile()
