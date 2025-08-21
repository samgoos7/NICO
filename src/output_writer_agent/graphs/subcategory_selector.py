from langgraph.graph import StateGraph, START, END
from output_writer_agent.nodes.subcategory_selector import (
    SubcategoryState,
    SubcategoryInput,
    choose_category,
    choose_subcategory,
    choose_label,
)

def build_graph():
    builder = StateGraph(SubcategoryState, input_schema=SubcategoryInput)

    builder.add_node("choose_category", choose_category)
    builder.add_node("choose_subcategory", choose_subcategory)
    builder.add_node("choose_label", choose_label)

    builder.add_edge(START, "choose_category")
    builder.add_edge("choose_category", "choose_subcategory")
    builder.add_edge("choose_subcategory", "choose_label")
    builder.add_edge("choose_label", END)

    return builder.compile()


subcategory_selector_graph = build_graph()
