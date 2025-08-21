import os
from typing import Dict, List, Tuple
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from output_writer_agent.prompts.output_writing_prompts import GRANDPARENT_WRITING_PROMPT
from output_writer_agent.schemas.models import OverallState


def _batched(items: List[Tuple[int, str]], size: int):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def write_product_groups(state: OverallState) -> Dict[str, Dict[int, str]]:
    """Convert grandparent families into product groups."""
    family_structure = state.get("family_structure", [])
    entries: List[Tuple[int, str]] = []
    for fam in family_structure:
        gp = fam.get("grandparent_family", {})
        entries.append((gp.get("id"), gp.get("name", "")))

    result: Dict[int, str] = {}
    if os.getenv("AGENT_TEST_MODE") in {"1", "true", "on", "yes"}:
        for gp_id, name in entries:
            result[gp_id] = (name or "").upper()
        return {"product_groups": result}

    llm = ChatOpenAI(model="gpt-5-mini", reasoning_effort="minimal")
    for batch in _batched(entries, 50):
        ids, names = zip(*batch)
        human = "\n".join(names)
        messages = [SystemMessage(content=GRANDPARENT_WRITING_PROMPT), HumanMessage(content=human)]
        response = llm.invoke(messages)
        lines = [l.strip() for l in response.content.splitlines() if l.strip()]
        for gp_id, text in zip(ids, lines):
            result[gp_id] = text.upper()
    return {"product_groups": result}
