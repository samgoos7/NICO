from typing import Dict, Any, List
from family_structure_agent.schemas.models import OverallState
import logging

logger = logging.getLogger("family_structure")


def process_families_after_agent(state: OverallState) -> OverallState:  # type: ignore[override]
    """Normalize accumulated state['family_structure'] into final families list."""
    structure = state.get("family_structure", {})
    analyzed_csv = state.get("analyzed_csv", [])

    # If no structure or empty structure, default to one family per product
    if (
        not structure
        or "grandparents" not in structure
        or not structure.get("grandparents")
    ):
        families = []
        for row in analyzed_csv:
            families.append({
                "grandparent_family": None,
                "products": [{
                    "main_product": row,
                    "variants": [],
                    "total_products": 1,
                }],
                "total_products": 1,
            })
        return {"family_structure": families}

    # Build lookup
    by_id = {r.get("row_id"): r for r in analyzed_csv}
    grandparents = structure.get("grandparents", {})
    products = structure.get("products", {})
    families: List[Dict[str, Any]] = []

    for gp_id, gp in grandparents.items():
        # Fallback title if empty: use first product's name
        gp_products = gp.get("products", []) or []
        fallback_name = None
        if gp_products:
            first_pid = gp_products[0]
            fallback_name = by_id.get(first_pid, {}).get("product_name")
        title = gp.get("name") or fallback_name or "Family"
        entry = {
            "grandparent_family": {"id": gp_id, "name": title},
            "products": [],
        }
        total = 0
        for pid in gp.get("products", []):
            pinfo = products.get(pid, {})
            main = by_id.get(pinfo.get("main_product_id"), {})
            variants = [by_id.get(vid, {}) for vid in pinfo.get("variants", []) if by_id.get(vid)]
            entry["products"].append({
                "main_product": main,
                "variants": variants,
                "total_products": 1 + len(variants),
            })
            total += 1 + len(variants)
        entry["total_products"] = total
        families.append(entry)

    return {"family_structure": families}


# Keep the old function name for backwards compatibility
def postprocess(state: OverallState) -> OverallState:  # type: ignore[override]
    return process_families_after_agent(state)


