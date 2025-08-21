from typing import Dict, Any, List
import logging

from analyze_input_agent.schemas.models import OverallState

logger = logging.getLogger("analyze_input_simple")


def clean_analyzed_csv(state: OverallState) -> OverallState:  # type: ignore[override]
    analyzed_rows_all = state.get("analyzed_csv", [])

    sorted_rows = sorted(analyzed_rows_all, key=lambda x: x.get("row_id", 0))

    merged_rows: List[Dict[str, Any]] = []
    for row in sorted_rows:
        if row.get("image_only", False):
            logger.debug(f"Removing image-only row (row_id={row.get('row_id')}): {row.get('product_name')}")
            if merged_rows and row.get("images"):
                last_row = merged_rows[-1]
                last_row.setdefault("images", []).extend(row["images"])
            continue
        merged_rows.append(row)

    cleaned_rows = []
    for r in merged_rows:
        cleaned = {k: v for k, v in r.items() if k != "image_only"}
        cleaned_rows.append(cleaned)

    return {"analyzed_csv": cleaned_rows}


