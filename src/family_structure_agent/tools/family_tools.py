from __future__ import annotations

from typing import List, Dict, Any
from langchain_core.tools import tool, InjectedToolCallId  # legacy, will be removed when tools folder removed
from langchain_core.messages import ToolMessage
from typing_extensions import Annotated
from langgraph.types import Command

# Global state for the tool (reset per invocation)
_GLOBAL_GRANDPARENTS: Dict[int, Dict[str, Any]] = {}
_GLOBAL_PRODUCTS: Dict[int, Dict[str, Any]] = {}
_GLOBAL_NEXT_GP_ID: int = 1000

def get_global_structure() -> Dict[str, Any]:
    """Get the current global structure."""
    return {"grandparents": _GLOBAL_GRANDPARENTS.copy(), "products": _GLOBAL_PRODUCTS.copy()}

def reset_global_structure() -> None:
    """Reset the global structure."""
    global _GLOBAL_GRANDPARENTS, _GLOBAL_PRODUCTS, _GLOBAL_NEXT_GP_ID
    _GLOBAL_GRANDPARENTS.clear()
    _GLOBAL_PRODUCTS.clear()
    _GLOBAL_NEXT_GP_ID = 1000


@tool
def organize_product_structure(
    structure: List[Dict[str, Any]], 
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """Organize all products into a complete hierarchical structure in a single tool call.

    Args:
        structure: List of grandparent families, each containing:
            {
                "name": "Product Line Name",
                "description": "Brief description of the product line",
                "products": [
                    {
                        "main_product_id": 123,
                        "variant_ids": [124, 125]
                    },
                    {
                        "main_product_id": 126,
                        "variant_ids": []
                    }
                ]
            }
    """
    global _GLOBAL_NEXT_GP_ID, _GLOBAL_GRANDPARENTS, _GLOBAL_PRODUCTS
    grandparents: Dict[int, Dict[str, Any]] = {}
    products: Dict[int, Dict[str, Any]] = {}

    for grandparent_data in structure:
        gp_id = _GLOBAL_NEXT_GP_ID
        _GLOBAL_NEXT_GP_ID += 1
        
        grandparents[gp_id] = {
            "name": grandparent_data.get("name", ""),
            "description": grandparent_data.get("description", ""),
            "products": []
        }
        
        for product_data in grandparent_data.get("products", []):
            main_product_id = product_data.get("main_product_id")
            variant_ids = product_data.get("variant_ids", [])
            
            if main_product_id is not None:
                products[main_product_id] = {
                    "main_product_id": main_product_id,
                    "variants": variant_ids,
                    "grandparent_id": gp_id
                }
                grandparents[gp_id]["products"].append(main_product_id)

    # Merge normalized structure into global accumulators (append across batches)
    for gp_id, gp_info in grandparents.items():
        existing = _GLOBAL_GRANDPARENTS.get(gp_id)
        if existing is None:
            _GLOBAL_GRANDPARENTS[gp_id] = gp_info
        else:
            # Merge product lists if same id reused (should not happen due to monotonic id)
            merged_products = list({*existing.get("products", []), *gp_info.get("products", [])})
            existing["products"] = merged_products
    for pid, pinfo in products.items():
        _GLOBAL_PRODUCTS[pid] = pinfo
    
    # Following the original workflow pattern: only update messages in Command,
    # and let a subsequent node handle copying the structure to state
    return Command(update={
        "messages": [
            ToolMessage(
                content=f"Organized complete product structure: {len(grandparents)} grandparent families and {len(products)} product families.",
                tool_call_id=tool_call_id,
            )
        ],
    })


TOOLS = [organize_product_structure]


