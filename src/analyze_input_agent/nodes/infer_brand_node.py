import asyncio
import logging
import math
from typing import Optional, Dict, Any, List

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field

from analyze_input_agent.schemas.models import OverallState, BrandPick, BatchBrandOutput
from analyze_input_agent.utils.text import normalize_name
from analyze_input_agent.prompts.row_analysis import BRAND_INFER_SYSTEM, BRAND_INFER_BATCH_HUMAN
from analyze_input_agent.utils.config import is_test_mode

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

# BrandPick class moved to schemas/models.py to avoid duplication


async def infer_brand_node(state: "OverallState") -> "OverallState":  # type: ignore[override]
    rows = state["rows"]
    choices = state.get("unified_brand_choices") or []
    variants = state.get("unified_brand_variants") or {}

    if not choices:
        return {"analyzed_csv": []}

    norm_to_choice = {normalize_name(c): c for c in choices}

    contexts: List[str] = []
    for idx, row in enumerate(rows, start=1):
        context_bits: List[str] = []
        for key in ("product_name", "product_description", "product_specifications"):
            val = row.get(key)
            if val:
                context_bits.append(f"{key}: {val}")
        context_text = "\n".join(context_bits) or "(no details)"
        contexts.append(f"Row {idx}:\n{context_text}")
    context_text = "\n\n".join(contexts)

    system_prompt = BRAND_INFER_SYSTEM
    choices_text = "\n".join(f"- {c}" for c in choices)
    human_prompt = BRAND_INFER_BATCH_HUMAN.format(context_text=context_text, choices_text=choices_text)

    # Test mode: deterministically pick the first available choice to avoid LLM calls
    if is_test_mode():
        results: List[Dict[str, Any]] = []
        for row in rows:
            updated_row = dict(row)
            if choices:
                updated_row["brand_name"] = choices[0]
            results.append(updated_row)
        return {"analyzed_csv": results}

    classifier = ROW_LLM.with_structured_output(BatchBrandOutput)

    try:
        result: BatchBrandOutput = await classifier.ainvoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
        outputs: List[Dict[str, Any]] = []
        for row, pick in zip(rows, result.brands):
            raw_choice = (pick.choice or "").strip()
            if not raw_choice:
                continue
            norm = normalize_name(raw_choice)
            chosen = norm_to_choice.get(norm)
            if not chosen:
                continue
            updated_row = dict(row)
            updated_row["brand_name"] = chosen
            outputs.append(updated_row)
        return {"analyzed_csv": outputs}
    except Exception as err:
        logger.error(f"infer_brand_node failed: {err}")
        return {"analyzed_csv": []}



async def wait_between_brand_batches(state: "OverallState") -> "OverallState":  # type: ignore[override]
    """Sleep between brand batches to avoid rate limits."""
    rows = state.get("analyzed_csv", []) or []
    choices = state.get("unified_brand_choices") or []
    if not choices:
        return {"brand_has_more_batches": False}

    missing_rows: List[Dict[str, Any]] = []
    for r in rows:
        has_brand = any(r.get(f) for f in ["brand_name", "brand", "manufacturer", "supplier"])
        if not has_brand:
            missing_rows.append(r)

    batch_size = 100
    total_rows = len(missing_rows)
    total_batches = (total_rows + batch_size - 1) // batch_size if total_rows > 0 else 0
    current_index = state.get("brand_batch_index", 0) or 0
    next_index = current_index + 1
    has_more = next_index < total_batches
    if has_more and not is_test_mode():
        await asyncio.sleep(3)
    return {"brand_batch_index": next_index, "brand_has_more_batches": has_more}


def fanout_missing_brand_rows_batched(state: "OverallState"):
    """Send missing-brand rows in batches of 100 (10 per LLM call) to the infer_brand_node."""
    choices = state.get("unified_brand_choices") or []
    variants = state.get("unified_brand_variants") or {}
    if not choices:
        return []
    rows = state.get("analyzed_csv", []) or []

    missing_rows: List[Dict[str, Any]] = []
    for r in rows:
        has_brand = any(r.get(f) for f in ["brand_name", "brand", "manufacturer", "supplier"])
        if not has_brand:
            missing_rows.append(r)

    if not missing_rows:
        return []

    batch_size = 100
    batch_index = state.get("brand_batch_index", 0) or 0
    start = batch_index * batch_size
    end = start + batch_size
    batch = missing_rows[start:end]

    group_size = 10
    from langgraph.types import Send
    return [
        Send("infer_brand_node", {"rows": batch[i:i + group_size], "unified_brand_choices": choices, "unified_brand_variants": variants})
        for i in range(0, len(batch), group_size)
    ]


def continue_brand_fanout(state: "OverallState") -> "OverallState":  # type: ignore[override]
    """No-op node to continue brand fanout across batches without recomputing overview."""
    return {}

