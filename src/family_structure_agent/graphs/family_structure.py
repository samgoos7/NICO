import os
from langgraph.graph import StateGraph, START, END
import time

from family_structure_agent.schemas.models import InputState, OutputState, OverallState
from family_structure_agent.nodes.initialize import initialize
from family_structure_agent.nodes.prepare_agent import prepare_agent
from family_structure_agent.nodes.postprocess import process_families_after_agent
from family_structure_agent.nodes.finish import finish
from langchain_openai import ChatOpenAI
from family_structure_agent.prompts.family_prompts import SYSTEM_PROMPT
from langchain_core.messages import SystemMessage, BaseMessage
from typing import Dict, Any, List
import logging

logger = logging.getLogger("family_structure")

def _static_prompt(state: Dict[str, Any]) -> List[BaseMessage]:
    """Return the complete input messages for the ReAct agent (system prompt + state messages)."""
    system_msg = SystemMessage(content=SYSTEM_PROMPT)
    state_messages = state.get("messages", [])
    return [system_msg] + state_messages


def build_graph():
    builder = StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)
    builder.add_node("initialize", initialize)
    builder.add_node("prepare_agent", prepare_agent)
    # In test mode, avoid constructing real LLMs; provide a lightweight stub node.
    if os.getenv("AGENT_TEST_MODE") in {"1", "true", "on", "yes"}:
        def agent_stub(state):  # type: ignore[override]
            rows = state.get("analyzed_csv", [])
            if not rows:
                return {}
            first = rows[0]
            others = rows[1:]
            return {
                "family_structure": {
                    "grandparents": {1000: {"name": first.get("brand_name") or first.get("product_name") or "Family", "products": [first.get("row_id")] }},
                    "products": { first.get("row_id"): {"main_product_id": first.get("row_id"), "variants": [r.get("row_id") for r in others], "grandparent_id": 1000 }},
                }
            }
        builder.add_node("agent", agent_stub)
    else:
        # Single-LLM node with structured output replacing ReAct agent
        from family_structure_agent.schemas.models import OrganizeStructureModel

        def llm_batch_categorize(state: OverallState):  # type: ignore[override]
            rows = state.get("analyzed_csv", [])
            batch_index = state.get("batch_index", 0) or 0
            start = batch_index * 50
            end = min(len(rows), start + 50)
            batch_rows = rows[start:end]
            if not batch_rows:
                return {}

            llm = ChatOpenAI(model="gpt-5-mini", max_retries=3, reasoning_effort="high")
            model = llm.with_structured_output(OrganizeStructureModel)

            # Build messages (system + human)
            from family_structure_agent.prompts.family_prompts import build_products_human_message
            from langchain_core.messages import HumanMessage
            sys_msg = SystemMessage(content=SYSTEM_PROMPT)
            human_msg = HumanMessage(content=build_products_human_message(batch_rows))

            result = model.invoke([sys_msg, human_msg])
            data = result.model_dump()

            # Normalize into grandparents/products using a local accumulator on state
            next_gp = state.get("next_gp_id", 1000) or 1000
            family_structure = state.get("family_structure") or {"grandparents": {}, "products": {}}
            grandparents = family_structure.get("grandparents", {}).copy()
            products = family_structure.get("products", {}).copy()
            for gp in data.get("structure", []):
                gp_id = next_gp
                next_gp += 1
                grandparents[gp_id] = {
                    "name": gp.get("name", ""),
                    "description": gp.get("description", ""),
                    "products": [],
                }
                for group in gp.get("products", []):
                    # group may be dict or pydantic model
                    if hasattr(group, "model_dump"):
                        group = group.model_dump()
                    mid = group.get("main_product_id")
                    vids = group.get("variant_ids", [])
                    if mid is None:
                        continue
                    products[mid] = {
                        "main_product_id": mid,
                        "variants": vids,
                        "grandparent_id": gp_id,
                    }
                    grandparents[gp_id]["products"].append(mid)

            return {"family_structure": {"grandparents": grandparents, "products": products}, "next_gp_id": next_gp}

        builder.add_node("agent", llm_batch_categorize)

    # Batching nodes
    def next_batch(state: OverallState):  # type: ignore[override]
        batch_index = state.get("batch_index", 0) or 0
        rows = state.get("analyzed_csv", [])
        start = batch_index * 50
        end = min(len(rows), start + 50)
        if start >= len(rows):
            return {"messages": []}  # no-op
        batch_rows = rows[start:end]
        from family_structure_agent.prompts.family_prompts import build_products_human_message
        from langchain_core.messages import HumanMessage
        batch_msg = HumanMessage(content=build_products_human_message(batch_rows))
        return {"messages": [batch_msg]}

    def advance_or_finish(state: OverallState):  # type: ignore[override]
        batch_index = state.get("batch_index", 0) or 0
        rows = state.get("analyzed_csv", [])
        total_batches = (len(rows) + 49) // 50
        has_more = (batch_index + 1) < total_batches
        update = {"has_more": has_more}
        if has_more:
            update["batch_index"] = batch_index + 1
        return update

    def wait_between_batches(state: OverallState):  # type: ignore[override]
        time.sleep(3)
        return {}

    builder.add_node("next_batch", next_batch)
    builder.add_node("advance_or_finish", advance_or_finish)
    builder.add_node("wait_between_batches", wait_between_batches)
    builder.add_node("postprocess", process_families_after_agent)
    builder.add_node("finish", finish)

    builder.add_edge(START, "initialize")
    builder.add_edge("initialize", "prepare_agent")
    builder.add_edge("prepare_agent", "next_batch")
    builder.add_edge("next_batch", "agent")
    builder.add_edge("agent", "advance_or_finish")
    builder.add_conditional_edges(
        "advance_or_finish",
        lambda s: "next" if s.get("has_more") else "finish_batch",
        {"next": "wait_between_batches", "finish_batch": "postprocess"},
    )
    builder.add_edge("wait_between_batches", "next_batch")
    builder.add_edge("postprocess", "finish")
    builder.add_edge("finish", END)
    return builder.compile()


family_structure_graph = build_graph()


