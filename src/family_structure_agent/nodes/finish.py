from typing import List, Dict, Any
from family_structure_agent.schemas.models import OverallState, OutputState


def finish(state: OverallState) -> OutputState:  # type: ignore[override]
    families = state.get("family_structure", [])
    if not isinstance(families, list):
        families = []
    message = (
        f"Built {len(families)} families." if families else "No product families detected."
    )
    return {
        "status": "complete",
        "message": message,
        "family_structure": families,
    }


