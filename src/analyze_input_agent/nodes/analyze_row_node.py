import asyncio
import json
import logging
import math
import re
from typing import Dict, Any, Optional, List

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from analyze_input_agent.schemas.models import OverallState, RowDescription, BatchRowOutput
from analyze_input_agent.utils.text import strip_html
from analyze_input_agent.utils.config import is_test_mode
from analyze_input_agent.prompts.row_analysis import ROW_BATCH_SYSTEM, ROW_BATCH_HUMAN

logger = logging.getLogger("analyze_input_simple")

RPM = 1000
MAX_PARALLEL = math.floor(RPM / 60 * 0.8)
OPENAI_SEM = asyncio.Semaphore(MAX_PARALLEL)

ROW_LLM = None
if not is_test_mode():
    ROW_LLM = ChatOpenAI(
        model="gpt-5-mini",
        reasoning_effort="minimal",
        verbosity="low"
    )


async def analyze_row_node(state: "OverallState") -> "OverallState":  # type: ignore[override]
    rows = state["rows"]
    brand_catalogue = state.get("brand_catalogue")

    brand_catalogue_section = ""
    if brand_catalogue:
        lines = []
        for entry in brand_catalogue:
            if hasattr(entry, "name"):
                name = entry.name
                details = entry.manufacturer_details.model_dump() if hasattr(entry, "manufacturer_details") else {}
            else:
                name = entry.get("name", "Unknown Brand")
                details = entry.get("manufacturer_details", {})
            detail_lines = "\n  ".join(f"{k}: {v}" for k, v in details.items() if v)
            lines.append(f"- {name}:\n  {detail_lines}")
        if lines:
            brand_catalogue_section = (
                "Here is a list of known brands and their manufacturer details:\n" +
                "\n".join(lines) +
                "\n\nIf the brand in the input is similar to any of these, use the canonical name and details from above. Otherwise, treat as a new brand.\n"
            )

    system_prompt = ROW_BATCH_SYSTEM.format(brand_catalogue_section=brand_catalogue_section)

    clean_rows_data = [
        {k: v for k, v in r.items() if k not in ["supplier", "supplier_name"]}
        for r in rows
    ]
    human_prompt = ROW_BATCH_HUMAN.format(clean_row_data=json.dumps(clean_rows_data, ensure_ascii=False))

    # Test mode: synthesize deterministic extraction without LLM
    if is_test_mode():
        results: List[Dict[str, Any]] = []
        for row in rows:
            res: Dict[str, Any] = {
                "row_id": row.get("row_id"),
                "product_name": row.get("product_name") or row.get("name"),
                "product_description": row.get("product_description"),
                "product_specifications": row.get("product_specifications"),
                "ean": row.get("ean"),
                "sku": row.get("sku") or row.get("parent_sku") or row.get("child_sku"),
                "price": _safe_float(row.get("price")),
                "brand_name": row.get("brand_name") or row.get("brand") or row.get("manufacturer") or row.get("supplier"),
                "images": row.get("images", []) or [],
                "items_in_packaging": _safe_int(row.get("items_in_packaging")),
                "color": row.get("color"),
                "size": row.get("size"),
            }
            res["product_description"] = strip_html(res.get("product_description"))
            res["product_specifications"] = strip_html(res.get("product_specifications"))
            if res.get("items_in_packaging") is None:
                res["items_in_packaging"] = 1
            res["image_only"] = False
            results.append(res)
        return {"analyzed_csv": results}

    runnable = ROW_LLM.with_structured_output(BatchRowOutput)

    try:
        result: BatchRowOutput = await runnable.ainvoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
        outputs: List[Dict[str, Any]] = []
        for r, original in zip(result.rows, rows):
            res: Dict[str, Any] = r.model_dump()  # type: ignore[assignment]
            if not res.get("images"):
                res["images"] = original.get("images", [])
            for k, v in list(res.items()):
                if v == "":
                    res[k] = None
            res["product_description"] = strip_html(res.get("product_description"))
            res["product_specifications"] = strip_html(res.get("product_specifications"))
            if not res.get("brand_name"):
                res["brand_name"] = None
            if res.get("row_id") is None:
                res["row_id"] = original.get("row_id")
            items = _safe_int(res.get("items_in_packaging"))
            res["items_in_packaging"] = items if items is not None else 1
            if "color" not in res:
                res["color"] = None
            if "size" not in res:
                res["size"] = None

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

            has_images = bool(res.get("images"))
            no_desc_specs = not res.get("product_description") and not res.get("product_specifications")
            trivial_name = _is_trivial(res.get("product_name"))
            trivial_price = _is_trivial(res.get("price"))
            trivial_sku = _is_trivial(res.get("sku"))
            trivial_ean = _is_trivial(res.get("ean"))
            trivial_brand = _is_trivial(res.get("brand_name"))
            res["image_only"] = (
                has_images and no_desc_specs and trivial_name and trivial_price and trivial_sku and trivial_ean and trivial_brand
            )
            outputs.append(res)
        return {"analyzed_csv": outputs}
    except Exception as err:
        logger.error(f"analyze_row_node failed or timed out: {err}")
        error_results = []
        for row in rows:
            error_results.append({
                "row_id": row.get("row_id"),
                "product_name": None,
                "product_description": None,
                "product_specifications": None,
                "ean": None,
                "sku": None,
                "price": None,
                "brand_name": None,
                "images": row.get("images", []) or [],
                "items_in_packaging": 1,
                "color": None,
                "size": None,
                "image_only": False,
                "extraction_error": str(err),
            })
        return {"analyzed_csv": error_results}


async def wait_between_batches(state: "OverallState") -> "OverallState":  # type: ignore[override]
    """Sleep between batches to avoid rate limits."""
    total_rows = len(state.get("processed_rows", []))
    batch_size = 100
    total_batches = (total_rows + batch_size - 1) // batch_size if total_rows > 0 else 0
    current_index = state.get("batch_index", 0) or 0
    next_index = current_index + 1
    has_more = next_index < total_batches
    if has_more:
        await asyncio.sleep(3)
    return {"batch_index": next_index, "has_more_batches": has_more}


def fanout_rows_batched(state: "OverallState"):
    """Send rows in batches of 100 (10 per LLM call) to the analyze_row_node."""
    rows = state.get("processed_rows", [])
    if not rows:
        return []
    batch_size = 100
    batch_index = state.get("batch_index", 0) or 0
    start = batch_index * batch_size
    end = start + batch_size
    batch = rows[start:end]
    group_size = 10
    from langgraph.types import Send
    return [
        Send("analyze_row_node", {"rows": batch[i:i + group_size]})
        for i in range(0, len(batch), group_size)
    ]


def _safe_float(value: Any):
    try:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        s = str(value).strip()
        return float(s) if s else None
    except Exception:
        return None


def _safe_int(value: Any):
    try:
        if value is None:
            return None
        if isinstance(value, int):
            return value
        s = str(value).strip()
        return int(float(s)) if s else None
    except Exception:
        return None


