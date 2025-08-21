from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from analyze_input_agent.schemas.models import OverallState, InputState, OutputState
from analyze_input_agent.nodes.initialize_input import initialize_input
from analyze_input_agent.nodes.load_csv_file import load_csv_file
from analyze_input_agent.nodes.analyze_row_node import analyze_row_node, wait_between_batches, fanout_rows_batched
from analyze_input_agent.nodes.clean_analyzed_csv import clean_analyzed_csv
from analyze_input_agent.nodes.create_overview import create_overview
from analyze_input_agent.nodes.infer_brand_node import infer_brand_node, wait_between_brand_batches, fanout_missing_brand_rows_batched, continue_brand_fanout
from analyze_input_agent.nodes.recompute_overview_stats import recompute_overview_stats
from analyze_input_agent.nodes.check_completeness import check_completeness


def fanout_rows_all(state: "OverallState"):
    # Deprecated: kept for reference; not used in batching mode
    return [Send("analyze_row_node", {"rows": [r]}) for r in state.get("processed_rows", [])]


def fanout_missing_brand_rows(state: "OverallState"):
    choices = state.get("unified_brand_choices") or []
    variants = state.get("unified_brand_variants") or {}
    if not choices:
        return []
    rows = state.get("analyzed_csv", []) or []
    sends = []
    for r in rows:
        has_brand = any(r.get(f) for f in ["brand_name", "brand", "manufacturer", "supplier"])
        if not has_brand:
            sends.append(Send("infer_brand_node", {"rows": [r], "unified_brand_choices": choices, "unified_brand_variants": variants}))
    return sends


def build_graph():
    builder = StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)

    builder.add_node("initialize_input", initialize_input)
    builder.add_node("load_csv_file", load_csv_file)
    builder.add_node("analyze_row_node", analyze_row_node)
    builder.add_node("wait_between_batches", wait_between_batches)
    builder.add_node("clean_analyzed_csv", clean_analyzed_csv)
    builder.add_node("create_overview", create_overview)
    builder.add_node("infer_brand_node", infer_brand_node)
    builder.add_node("wait_between_brand_batches", wait_between_brand_batches)
    builder.add_node("continue_brand_fanout", continue_brand_fanout)
    builder.add_node("recompute_overview_stats", recompute_overview_stats)
    builder.add_node("check_completeness", check_completeness)

    builder.add_edge(START, "initialize_input")
    builder.add_edge("initialize_input", "load_csv_file")

    # Batched fanout: send a batch, wait, then continue until done
    builder.add_conditional_edges("load_csv_file", fanout_rows_batched, ["analyze_row_node"])
    builder.add_edge("analyze_row_node", "wait_between_batches")
    builder.add_conditional_edges("wait_between_batches", lambda s: "load_csv_file" if s.get("has_more_batches") else "clean_analyzed_csv", {"load_csv_file": "load_csv_file", "clean_analyzed_csv": "clean_analyzed_csv"})
    builder.add_edge("clean_analyzed_csv", "create_overview")
    # Batched brand inference: fan out a batch, wait, then continue until done
    builder.add_conditional_edges("create_overview", fanout_missing_brand_rows_batched, ["infer_brand_node"])
    builder.add_conditional_edges("continue_brand_fanout", fanout_missing_brand_rows_batched, ["infer_brand_node"])
    builder.add_edge("infer_brand_node", "wait_between_brand_batches")
    builder.add_conditional_edges("wait_between_brand_batches", lambda s: "continue_brand_fanout" if s.get("brand_has_more_batches") else "recompute_overview_stats", {"continue_brand_fanout": "continue_brand_fanout", "recompute_overview_stats": "recompute_overview_stats"})
    builder.add_edge("create_overview", "recompute_overview_stats")
    builder.add_edge("recompute_overview_stats", "check_completeness")
    builder.add_edge("check_completeness", END)

    return builder.compile()


analyze_input_simple_graph = build_graph()


