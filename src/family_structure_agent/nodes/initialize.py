from typing import List, Dict, Any
from langchain_core.messages import HumanMessage
from pydantic import ValidationError
from family_structure_agent.schemas.models import InputState, OverallState, AnalyzedCSVInputModel
from family_structure_agent.prompts.family_prompts import build_products_human_message
import logging

logger = logging.getLogger("family_structure")


def initialize(state: InputState) -> OverallState:  # type: ignore[override]
    """Validate inputs and prepare for family structure analysis.

    Uses pydantic to strictly validate that input contains only `analyzed_csv`
    with the expected row structure. On validation failure, short-circuits to END
    with an error status/message.
    """
    try:
        model = AnalyzedCSVInputModel.model_validate(state)  # type: ignore[arg-type]
        rows = [r.model_dump() for r in model.analyzed_csv]
    except ValidationError as ve:
        logger.error("Input validation failed: %s", ve)
        raise ValueError(
            {
                "status": "error",
                "message": "Invalid input: expected analyzed_csv with proper row schema",
            }
        )
    if not rows:
        raise ValueError(
            {
                "status": "error",
                "message": "analyzed_csv is required and cannot be empty",
            }
        )

    # Initialize empty hierarchical structure
    # (predefined structure support can be added later if needed)
    initial_structure = {
        "grandparents": {},
        "products": {}
    }

    # Create human message with all product data
    human_msg = HumanMessage(content=build_products_human_message(rows))

    logger.info("Initialised with %d rows", len(rows))

    return {
        "analyzed_csv": rows,  # normalized by pydantic
        "family_structure": initial_structure,
        "messages": [human_msg],  # Initialize with product data message
    }


