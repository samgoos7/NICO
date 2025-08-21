import os
from typing import Dict, List, Tuple
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from output_writer_agent.prompts.output_writing_prompts import PARENT_WRITING_PROMPT, BATCH_VERTICAL_CLASSIFICATION_PROMPT
from output_writer_agent.schemas.models import OverallState, BatchVerticalClassification
from output_writer_agent.utils.sku_utils import add_supplier_prefix


def _batched(items: List[Tuple[int, str, str]], size: int):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def write_parent_skus(state: OverallState) -> Dict[str, Dict[int, str]]:
    """Convert parent products into parent SKUs and classify their verticals."""
    family_structure = state.get("family_structure", [])
    supplier = state.get("supplier", "")
    product_groups = state.get("product_groups", {})
    
    # Build entries with grandparent information and variant context
    entries: List[Tuple[int, str, str]] = []  # (row_id, product_info, grandparent_name)
    for fam in family_structure:
        gp_id = fam.get("grandparent_family", {}).get("id")
        grandparent_name = product_groups.get(gp_id, "UNKNOWN")
        
        for prod in fam.get("products", []):
            main = prod.get("main_product", {})
            variants = prod.get("variants", [])
            
            # Build comprehensive product information including variants
            main_name = main.get("product_name", "")
            variant_names = [v.get("product_name", "") for v in variants if v.get("product_name")]
            
            # Create product info that includes main product and its variants
            if variant_names:
                product_info = f"{main_name} (variants: {', '.join(variant_names)})"
            else:
                product_info = main_name
                
            entries.append((main.get("row_id"), product_info, grandparent_name))

    result: Dict[int, str] = {}
    verticals_result: Dict[int, str] = {}
    
    if os.getenv("AGENT_TEST_MODE") in {"1", "true", "on", "yes"}:
        for pid, product_info, gp_name in entries:
            # In test mode, extract main product name from product_info
            main_name = product_info.split(" (variants:")[0]  # Remove variant info for test mode
            
            # Create parent SKU based on grandparent
            if gp_name and gp_name != "UNKNOWN":
                base_sku = f"{gp_name}_{main_name}".upper().replace(" ", "_")
            else:
                base_sku = main_name.upper().replace(" ", "_")
            # Add supplier prefix
            sku = add_supplier_prefix(base_sku, supplier)
            result[pid] = sku
            # In test mode, assign default vertical
            verticals_result[pid] = "Home, cooking & household"
        return {"parent_skus": result, "parent_verticals": verticals_result}

    llm = ChatOpenAI(model="gpt-5-mini", reasoning_effort="minimal")
    batch_vertical_llm = llm.with_structured_output(BatchVerticalClassification)
    
    for batch in _batched(entries, 50):
        ids, product_infos, gp_names = zip(*batch)
        # Format input as "product_info | grandparent_name"
        human = "\n".join(f"{product_info} | {gp_name}" for product_info, gp_name in zip(product_infos, gp_names))
        
        # Generate parent SKUs
        sku_messages = [SystemMessage(content=PARENT_WRITING_PROMPT), HumanMessage(content=human)]
        sku_response = llm.invoke(sku_messages)
        sku_lines = [l.strip() for l in sku_response.content.splitlines() if l.strip()]
        
        # Batch classify verticals for all products in this batch
        vertical_messages = [SystemMessage(content=BATCH_VERTICAL_CLASSIFICATION_PROMPT), HumanMessage(content=human)]
        try:
            vertical_response = batch_vertical_llm.invoke(vertical_messages)
            batch_verticals = vertical_response.verticals
        except Exception:
            # Fallback to default vertical for all products in batch if classification fails
            batch_verticals = ["Home, cooking & household"] * len(ids)
        
        # Ensure we have the right number of verticals (pad with default if needed)
        if len(batch_verticals) < len(ids):
            batch_verticals.extend(["Home, cooking & household"] * (len(ids) - len(batch_verticals)))
        
        # Process SKUs and verticals
        for pid, sku_text, vertical in zip(ids, sku_lines, batch_verticals):
            # Add supplier prefix to LLM-generated SKUs
            sku_with_prefix = add_supplier_prefix(sku_text.upper(), supplier)
            result[pid] = sku_with_prefix
            verticals_result[pid] = vertical
    
    return {"parent_skus": result, "parent_verticals": verticals_result}
