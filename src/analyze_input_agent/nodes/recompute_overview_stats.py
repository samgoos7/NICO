import re
from typing import Any, Dict, List

from analyze_input_agent.schemas.models import OverallState


def recompute_overview_stats(state: "OverallState") -> "OverallState":  # type: ignore[override]
    analyzed_rows_all = state.get("analyzed_csv", []) or []

    slug_regex = re.compile(r"^[a-z0-9]+(?:[-_][a-z0-9]+)+$")

    def _is_trivial(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, (int, float)):
            return value == 0 or value == 0.0
        if isinstance(value, str):
            s = value.strip()
            return s == "" or bool(slug_regex.fullmatch(s.lower()))
        return False

    def is_image_only_row(r: Dict[str, Any]) -> bool:
        if not r.get("images"):
            return False
        no_desc_specs = not r.get("product_description") and not r.get("product_specifications")
        return (
            no_desc_specs and
            _is_trivial(r.get("product_name")) and
            _is_trivial(r.get("price")) and
            _is_trivial(r.get("sku")) and
            _is_trivial(r.get("ean")) and
            _is_trivial(r.get("brand_name"))
        )

    product_rows = [r for r in analyzed_rows_all if not is_image_only_row(r)]
    total_rows = len(product_rows)

    rows_with_sku = 0
    rows_with_ean = 0
    rows_with_price = 0
    rows_with_brand_name = 0

    for row in product_rows:
        if any(row.get(f) for f in ["parent_sku", "child_sku", "sku", "SKU", "article_number", "product_code"]):
            rows_with_sku += 1
        if any(row.get(f) for f in ["ean", "EAN", "barcode", "upc", "gtin"]):
            rows_with_ean += 1
        if any(row.get(f) for f in ["price", "rrp", "msrp", "retail_price", "wholesale_price", "cost"]):
            rows_with_price += 1
        if any(row.get(f) for f in ["brand_name", "brand", "manufacturer", "supplier"]):
            rows_with_brand_name += 1

    completeness = (
        (rows_with_sku + rows_with_ean + rows_with_price + rows_with_brand_name) / (max(total_rows, 1) * 4)
    ) * 100

    incomplete_rows_count = 0
    for row in product_rows:
        missing_ean = not any(row.get(f) for f in ["ean", "EAN", "barcode", "upc", "gtin"])
        missing_price = not any(row.get(f) for f in ["price", "rrp", "msrp", "retail_price", "wholesale_price", "cost"])
        missing_brand = not any(row.get(f) for f in ["brand_name", "brand", "manufacturer", "supplier"])
        missing_sku = not any(row.get(f) for f in ["parent_sku", "child_sku", "sku", "SKU", "article_number", "product_code"])
        if missing_ean or missing_price or missing_brand or missing_sku:
            incomplete_rows_count += 1

    prev_overview = state.get("csv_overview") or {}
    brand_catalogue = state.get("brand_catalogue") or []
    overview = {
        "total_rows": total_rows,
        "rows_with_sku": rows_with_sku,
        "rows_with_ean": rows_with_ean,
        "rows_with_price": rows_with_price,
        "rows_with_brand_name": rows_with_brand_name,
        "completeness_percentage": round(completeness, 2),
        "sku_percentage": round((rows_with_sku / total_rows) * 100, 2) if total_rows > 0 else 0,
        "ean_percentage": round((rows_with_ean / total_rows) * 100, 2) if total_rows > 0 else 0,
        "price_percentage": round((rows_with_price / total_rows) * 100, 2) if total_rows > 0 else 0,
        "brand_name_percentage": round((rows_with_brand_name / total_rows) * 100, 2) if total_rows > 0 else 0,
        "brand_names": [entry.model_dump() for entry in brand_catalogue] if hasattr(brand_catalogue, "__iter__") else prev_overview.get("brand_names", []),
        "brand_unification": prev_overview.get("brand_unification", {}),
        "incomplete_rows_count": incomplete_rows_count,
    }
    return {"csv_overview": overview}


