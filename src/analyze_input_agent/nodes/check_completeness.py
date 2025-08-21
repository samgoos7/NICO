from typing import Dict, Any, List

from analyze_input_agent.schemas.models import OverallState, OutputState


def check_completeness(state: OverallState) -> OutputState:  # type: ignore[override]
    analyzed = state.get("analyzed_csv", [])
    brand_catalogue = state.get("brand_catalogue", [])

    if not analyzed:
        raise ValueError(
            {
                "status": "error",
                "message": "No data analyzed.",
                "analyzed_csv": [],
                "missing_values": None,
                "brand_catalogue": [],
            }
        )

    key_field_sets = {
        "ean": ["ean", "EAN", "barcode", "upc", "gtin"],
        "price": ["price", "rrp", "msrp", "retail_price", "wholesale_price", "cost"],
        "brand_name": ["brand_name", "brand", "manufacturer", "supplier"],
        "sku": ["parent_sku", "child_sku", "sku", "SKU", "article_number", "product_code"],
    }

    missing_rows: List[Dict[str, Any]] = []
    for row in analyzed:
        missing_fields = []
        for canonical, variants in key_field_sets.items():
            if not any(row.get(f) for f in variants):
                missing_fields.append(canonical)
        if missing_fields:
            missing_rows.append({"row_id": row.get("row_id"), "missing": missing_fields})

    if len(missing_rows) >= 10:
        return {
            "status": "incomplete",
            "message": f"{len(missing_rows)} rows with missing critical information (threshold ≥10). Too much data missing for user completion - manual data preparation required.",
            "analyzed_csv": analyzed,
            "missing_values": missing_rows,
            "brand_catalogue": brand_catalogue,
        }

    if missing_rows:
        return {
            "status": "missing",
            "message": f"{len(missing_rows)} row(s) have missing data that can be completed by user input.",
            "analyzed_csv": analyzed,
            "missing_values": missing_rows,
            "brand_catalogue": brand_catalogue,
        }
    else:
        return {
            "status": "complete",
            "message": "All rows are complete and ready for processing.",
            "analyzed_csv": analyzed,
            "missing_values": None,
            "brand_catalogue": brand_catalogue,
        }


