from family_structure_agent.schemas.models import OverallState
from family_structure_agent.tools.family_tools import reset_global_structure
import logging

logger = logging.getLogger("family_structure")


def prepare_agent(state: OverallState) -> OverallState:  # type: ignore[override]
    """Node that prepares the global state before ReAct agent runs."""
    # Reset global store for isolated agent run
    reset_global_structure()
    
    messages = state.get("messages", [])
    logger.info("Prepared for agent execution - messages count: %d", len(messages))
    if messages:
        logger.info("First message type: %s", type(messages[0]).__name__)
        logger.info("First message content preview: %s", str(messages[0].content)[:100] + "..." if len(str(messages[0].content)) > 100 else str(messages[0].content))
    
    # Initialize batch index
    return {"batch_index": 0}


