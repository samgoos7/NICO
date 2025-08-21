from langgraph.graph import StateGraph, START, END
from output_writer_agent.schemas.models import OverallState, InputModel, OutputModel
from output_writer_agent.nodes.initialize import initialize
from output_writer_agent.nodes.grandparent_writer import write_product_groups
from output_writer_agent.nodes.parent_writer import write_parent_skus
from output_writer_agent.nodes.reorganize_catalog import reorganize_catalog
from output_writer_agent.nodes.finalize import finalize
from output_writer_agent.graphs.subcategory_selector import subcategory_selector_graph
from output_writer_agent.graphs.seo_writer import seo_writer_graph
from output_writer_agent.nodes.apply_seo import apply_seo_to_products
from output_writer_agent.nodes.subcategory_selector import (
    fanout_subcategories_batched,
    wait_between_subcategory_batches,
    continue_subcategory_fanout,
)


def _seo_router(state: OverallState):
    return "seo" if state.get("languages") else "skip"


def build_graph():
    builder = StateGraph(OverallState, input_schema=InputModel, output_schema=OutputModel)

    builder.add_node("initialize", initialize)
    builder.add_node("grandparent_step", write_product_groups)
    builder.add_node("parent_step", write_parent_skus)
    builder.add_node("reorganize_step", reorganize_catalog)
    builder.add_node("seo_writer", seo_writer_graph)
    builder.add_node("apply_seo", apply_seo_to_products)
    builder.add_node("finalize", finalize)
    builder.add_node("wait_between_subcategory_batches", wait_between_subcategory_batches)
    builder.add_node("continue_subcategory_fanout", continue_subcategory_fanout)
    builder.add_node("subcategory_selector", subcategory_selector_graph)

    builder.add_edge(START, "initialize")
    builder.add_edge("initialize", "grandparent_step")

    builder.add_edge("grandparent_step", "parent_step")
    builder.add_conditional_edges("parent_step", fanout_subcategories_batched, ["subcategory_selector"])
    builder.add_conditional_edges("continue_subcategory_fanout", fanout_subcategories_batched, ["subcategory_selector"])
    builder.add_edge("subcategory_selector", "wait_between_subcategory_batches")
    builder.add_conditional_edges(
        "wait_between_subcategory_batches",
        lambda s: "continue_subcategory_fanout" if s.get("subcategory_has_more_batches") else "reorganize_step",
        {"continue_subcategory_fanout": "continue_subcategory_fanout", "reorganize_step": "reorganize_step"},
    )

    builder.add_conditional_edges(
        "reorganize_step", _seo_router, {"seo": "seo_writer", "skip": "finalize"}
    )
    builder.add_edge("seo_writer", "apply_seo")
    builder.add_edge("apply_seo", "finalize")
    builder.add_edge("finalize", END)

    return builder.compile()


output_writer_graph = build_graph()
