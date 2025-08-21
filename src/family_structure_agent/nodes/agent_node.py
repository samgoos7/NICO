import os
from typing import List, Dict, Any

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage, BaseMessage
from langgraph.prebuilt import create_react_agent

from family_structure_agent.schemas.models import OverallState
from family_structure_agent.prompts.family_prompts import SYSTEM_PROMPT
from family_structure_agent.tools.family_tools import TOOLS


def _to_langchain_messages(messages: List[Dict[str, Any]]):
    out = [SystemMessage(content=SYSTEM_PROMPT)]
    for m in messages or []:
        if m.get("type") == "human":
            out.append(HumanMessage(content=m.get("content", "")))
        elif m.get("type") == "tool":
            out.append(ToolMessage(content=m.get("content", ""), tool_call_id=m.get("tool_call_id", "")))
    return out


def agent_node(state: OverallState) -> OverallState:  # type: ignore[override]
    # Test mode: skip LLM and return a trivial single-family grouping
    if os.getenv("AGENT_TEST_MODE") in {"1", "true", "on", "yes"}:
        rows = state.get("analyzed_csv", [])
        if not rows:
            return {}
        first = rows[0]
        others = [r for r in rows[1:]]
        return {
            "family_structure": {
                "grandparents": {1000: {"name": first.get("brand_name") or "Family", "products": [first.get("row_id")] }},
                "products": { first.get("row_id"): {"main_product_id": first.get("row_id"), "variants": [r.get("row_id") for r in others], "grandparent_id": 1000 }},
            }
        }

    # Real ReAct agent with tools
    messages: list[BaseMessage] = state.get("messages", [])  # type: ignore[assignment]
    model = ChatOpenAI(model="gpt-5-mini", reasoning_effort="low")
    # Bind a single tool call over the entire dataset
    # Enforce single tool call: disable parallel tool calls and force a single decision
    bound = model.bind_tools(TOOLS, parallel_tool_calls=False)
    agent = create_react_agent(bound, tools=TOOLS, prompt=lambda s: s.get("messages"))
    prior_messages: list[BaseMessage] = state.get("messages", [])  # type: ignore[assignment]
    result = agent.invoke({"messages": prior_messages})
    merged_messages = result.get("messages", [])
    # If the tool used Command to update state, the family_structure will already be
    # present on the outer state in downstream nodes. As a safety, also attempt to
    # extract a normalized structure from any ToolMessage content.
    tool_struct = None
    for m in merged_messages:
        if isinstance(m, ToolMessage) and isinstance(m.content, dict) and m.content.get("grandparents"):
            tool_struct = m.content
            break
    if tool_struct:
        return {"family_structure": tool_struct, "messages": merged_messages}
    return {"messages": merged_messages}


