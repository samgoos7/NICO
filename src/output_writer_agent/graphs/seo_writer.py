from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from output_writer_agent.schemas.models import (
    SeoWriterState,
    SeoWriterInput,
    SeoWriterOutput,
)
from output_writer_agent.nodes.seo_writer import (
    write_seo_grandparents,
    write_seo_products,
)


def conditional_grandparent_routing(state: SeoWriterState):
    """
    Check if any grandparent family has variants and route accordingly.
    Returns Send objects for grandparent processing if variants exist,
    or routes to skip_grandparents if no variants found.
    """
    catalog = state.get("reorganized_catalog", [])
    if catalog and not isinstance(catalog[0], dict):
        catalog = [g.model_dump() for g in catalog]
    
    # Check if any product has variants
    has_variants = False
    for group in catalog:
        products = group.get("products", [])
        for product in products:
            variants = product.get("variants", [])
            if variants:  # If any product has variants
                has_variants = True
                break
        if has_variants:
            break
    
    if has_variants:
        # Fanout to grandparent processing for each language
        return [
            Send("seo_grandparents", {"language": lang, "reorganized_catalog": catalog})
            for lang in state.get("languages", [])
        ]
    else:
        # Skip grandparent processing
        return [Send("skip_grandparents", state)]


def fanout_products(state: SeoWriterState):
    catalog = state.get("reorganized_catalog", [])
    if catalog and not isinstance(catalog[0], dict):
        catalog = [g.model_dump() for g in catalog]
    return [
        Send("seo_products", {"language": lang, "reorganized_catalog": catalog})
        for lang in state.get("languages", [])
    ]


def passthrough(state: SeoWriterState) -> SeoWriterState:
    return state


def skip_grandparents(state: SeoWriterState) -> SeoWriterState:
    """
    Skip grandparent processing and initialize empty grandparent results for all languages.
    This is used when no variants exist in any products.
    """
    languages = state.get("languages", [])
    result = {}
    
    # Initialize empty grandparent name and description dictionaries for all languages
    for lang in languages:
        result[f"parent_grandparent_name_{lang}"] = {}
        result[f"parent_grandparent_description_{lang}"] = {}
    
    return result


def fanout_products_after_skip(state: SeoWriterState):
    """Fanout to product processing after skipping grandparents."""
    catalog = state.get("reorganized_catalog", [])
    if catalog and not isinstance(catalog[0], dict):
        catalog = [g.model_dump() for g in catalog]
    return [
        Send("seo_products", {"language": lang, "reorganized_catalog": catalog})
        for lang in state.get("languages", [])
    ]


def build_graph():
    builder = StateGraph(
        SeoWriterState, input_schema=SeoWriterInput, output_schema=SeoWriterOutput
    )

    builder.add_node("start", passthrough)
    builder.add_node("seo_grandparents", write_seo_grandparents)
    builder.add_node("skip_grandparents", skip_grandparents)
    builder.add_node("collect_grandparents", passthrough)
    builder.add_node("seo_products", write_seo_products)

    builder.add_edge(START, "start")
    builder.add_conditional_edges("start", conditional_grandparent_routing, ["seo_grandparents", "skip_grandparents"])
    builder.add_edge("seo_grandparents", "collect_grandparents")
    builder.add_conditional_edges("collect_grandparents", fanout_products, ["seo_products"])
    builder.add_conditional_edges("skip_grandparents", fanout_products_after_skip, ["seo_products"])
    builder.add_edge("seo_products", END)

    return builder.compile()


seo_writer_graph = build_graph()
