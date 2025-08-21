import os
import json
import logging
import asyncio
from typing import TypedDict, Dict, List, Any, Optional
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from output_writer_agent.schemas.models import OverallState

logger = logging.getLogger(__name__)

# ---------------- Subcategory subgraph nodes -----------------

class SubcategoryState(TypedDict, total=False):
    """State for subcategory selection."""
    input_data: str
    product_name: str
    product_description: str
    product_specifications: str
    brand_name: str
    price: float
    sku: str
    row_id: int
    main_category: str
    subcategory: str
    label: str
    error: Optional[str]
    parent_categories: Dict[int, Dict[str, str]]


class SubcategoryInput(BaseModel):
    row_id: int
    input_data: str
    product_name: str
    product_description: str
    product_specifications: str
    brand_name: str
    price: float
    sku: str


TEST_MAIN_CATEGORY = "TestMain"
TEST_SUBCATEGORY = "TestSub"
TEST_LABEL = "TestLabel"


def _load_categories() -> Dict:
    """Load categories configuration from data/categories.json."""
    try:
        base_dir = os.path.dirname(os.path.dirname(__file__))
        categories_file = os.path.join(base_dir, "data", "categories.json")
        if not os.path.exists(categories_file):
            return {"categories": []}
        with open(categories_file, "r") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading categories: {e}")
        return {"categories": []}


def _get_all_categories() -> List[str]:
    data = _load_categories()
    return [c.get("name", "") for c in data.get("categories", [])]


def _get_subcategories(category: str) -> List[str]:
    data = _load_categories()
    for c in data.get("categories", []):
        if c.get("name") == category:
            return [s.get("name", "") for s in c.get("subcategories", [])]
    return []


def _get_labels(category: str, subcategory: str) -> List[str]:
    data = _load_categories()
    for c in data.get("categories", []):
        if c.get("name") == category:
            for s in c.get("subcategories", []):
                if s.get("name") == subcategory:
                    return s.get("labels", [])
    return []


_llm = ChatOpenAI(model="gpt-5-mini", temperature=0.2, reasoning_effort="minimal")


def choose_category(state: SubcategoryState) -> SubcategoryState:
    """Select main category for product."""
    try:
        if os.getenv("AGENT_TEST_MODE") in {"1", "true", "on", "yes"}:
            return {"main_category": TEST_MAIN_CATEGORY}

        product_name = state.get("product_name", "")
        product_description = state.get("product_description", "")
        product_specifications = state.get("product_specifications", "")
        brand_name = state.get("brand_name", "")
        price = state.get("price", 0.0)
        sku = state.get("sku", "")
        
        categories = _get_all_categories()
        if not categories:
            return {"main_category": "Unknown Category"}
        
        # Create comprehensive product information
        product_info = f"""Product Name: {product_name}
Brand: {brand_name}
Price: €{price}
SKU: {sku}

Product Description:
{product_description}

Product Specifications:
{product_specifications}"""
        
        prompt = (
            "You are a product categorization expert. Based on the comprehensive product information provided, "
            "select the most appropriate main category from the list below:\n\n"
            + "\n".join(f"- {c}" for c in categories)
            + f"\n\nProduct Information:\n{product_info}\n\nRespond with just the exact name of the most appropriate category from the list."
        )
        response = _llm.invoke(prompt).content.strip()
        if response in categories:
            main_category = response
        else:
            main_category = categories[0]
        return {"main_category": main_category}
    except Exception as e:
        return {"main_category": "Unknown Category", "error": str(e)}


def choose_subcategory(state: SubcategoryState) -> SubcategoryState:
    """Select subcategory based on main category."""
    try:
        if os.getenv("AGENT_TEST_MODE") in {"1", "true", "on", "yes"}:
            return {"subcategory": TEST_SUBCATEGORY}

        product_name = state.get("product_name", "")
        product_description = state.get("product_description", "")
        product_specifications = state.get("product_specifications", "")
        brand_name = state.get("brand_name", "")
        price = state.get("price", 0.0)
        sku = state.get("sku", "")
        category = state.get("main_category", "")
        
        subs = _get_subcategories(category)
        if not subs:
            return {"subcategory": "Unknown Subcategory"}
        
        # Create comprehensive product information
        product_info = f"""Product Name: {product_name}
Brand: {brand_name}
Price: €{price}
SKU: {sku}

Product Description:
{product_description}

Product Specifications:
{product_specifications}"""
        
        prompt = (
            "You are a product categorization expert. Based on the comprehensive product information provided, "
            f"select the most appropriate subcategory for the main category '{category}' from the list below:\n\n"
            + "\n".join(f"- {s}" for s in subs)
            + f"\n\nProduct Information:\n{product_info}\n\nRespond with just the exact name of the most appropriate subcategory from the list."
        )
        response = _llm.invoke(prompt).content.strip()
        if response in subs:
            subcategory = response
        else:
            subcategory = subs[0]
        return {"subcategory": subcategory}
    except Exception as e:
        return {"subcategory": "Unknown Subcategory", "error": str(e)}


def choose_label(state: SubcategoryState) -> Dict[str, Dict[int, Dict[str, str]]]:
    """Select label based on main category and subcategory and return mapping for parent."""
    try:
        row_id = state.get("row_id")
        if os.getenv("AGENT_TEST_MODE") in {"1", "true", "on", "yes"}:
            label = TEST_LABEL
        else:
            product_name = state.get("product_name", "")
            product_description = state.get("product_description", "")
            product_specifications = state.get("product_specifications", "")
            brand_name = state.get("brand_name", "")
            price = state.get("price", 0.0)
            sku = state.get("sku", "")
            category = state.get("main_category", "")
            subcategory = state.get("subcategory", "")
            
            labels = _get_labels(category, subcategory)
            if not labels:
                label = "Unknown Label"
            else:
                # Create comprehensive product information
                product_info = f"""Product Name: {product_name}
Brand: {brand_name}
Price: €{price}
SKU: {sku}

Product Description:
{product_description}

Product Specifications:
{product_specifications}"""
                
                prompt = (
                    "You are a product categorization expert. Based on the comprehensive product information provided, "
                    f"select the most appropriate label for subcategory '{subcategory}' in main category '{category}':\n\n"
                    + "\n".join(f"- {l}" for l in labels)
                    + f"\n\nProduct Information:\n{product_info}\n\nRespond with just the exact name of the most appropriate label from the list."
                )
                response = _llm.invoke(prompt).content.strip()
                label = response if response in labels else labels[0]
        result = {
            row_id: {
                "main_category": state.get("main_category", ""),
                "subcategory": state.get("subcategory", ""),
                "label": label,
            }
        }
        return {"parent_categories": result}
    except Exception as e:
        return {"parent_categories": {state.get("row_id"): {"main_category": "Unknown", "subcategory": "Unknown", "label": "Unknown"}}, "error": str(e)}


# ---------------- Fanout helpers for main graph -----------------

def _collect_main_products(state: OverallState) -> List[Dict[str, Any]]:
    families = state.get("family_structure", []) or []
    products: List[Dict[str, Any]] = []
    for fam in families:
        for prod in fam.get("products", []):
            main = prod.get("main_product", {})
            products.append(main)
    return products


def fanout_subcategories_batched(state: OverallState):
    """Send main products in batches of 50 to the subcategory_selector subgraph."""
    mains = _collect_main_products(state)
    if not mains:
        return []
    batch_size = 50
    batch_index = state.get("subcategory_batch_index", 0) or 0
    start = batch_index * batch_size
    end = start + batch_size
    batch = mains[start:end]
    from langgraph.types import Send
    sends = []
    for mp in batch:
        row_id = mp.get("row_id")
        input_data = mp.get("product_name", "")
        product_name = mp.get("product_name", "")
        product_description = mp.get("product_description", "")
        product_specifications = mp.get("product_specifications", "")
        brand_name = mp.get("brand_name", "")
        price = mp.get("price", 0.0)
        sku = mp.get("sku", "")
        
        sends.append(Send("subcategory_selector", {
            "row_id": row_id,
            "input_data": input_data,
            "product_name": product_name,
            "product_description": product_description,
            "product_specifications": product_specifications,
            "brand_name": brand_name,
            "price": price,
            "sku": sku
        }))
    return sends


async def wait_between_subcategory_batches(state: OverallState) -> OverallState:
    """Update batching state and optionally sleep between batches."""
    mains = _collect_main_products(state)
    total = len(mains)
    batch_size = 50
    total_batches = (total + batch_size - 1) // batch_size if total > 0 else 0
    current_index = state.get("subcategory_batch_index", 0) or 0
    next_index = current_index + 1
    has_more = next_index < total_batches
    # No actual sleep in tests; but keep await for API similarity
    if has_more:
        await asyncio.sleep(0)
    return {"subcategory_batch_index": next_index, "subcategory_has_more_batches": has_more}


def continue_subcategory_fanout(state: OverallState) -> OverallState:  # type: ignore[override]
    """No-op node to continue subcategory fanout across batches."""
    return {}
