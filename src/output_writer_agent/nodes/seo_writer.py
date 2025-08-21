import os
from typing import Any, Dict, List, Tuple, TypeVar

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from output_writer_agent.prompts.output_writing_prompts import (
    SEO_GRANDPARENT_PROMPT,
    SEO_PRODUCT_PROMPT,
)
from output_writer_agent.schemas.models import (
    SeoWriterState,
    SeoGrandparentBatchOutput,
    SeoGrandparentEntry,
    SeoProductBatchOutput,
    SeoProductText,
)

LANGUAGE_NAMES = {
    "NL": "Dutch",
    "ENG": "English",
    "FR": "French",
    "GER": "German",
    "ESP": "Spanish",
    "ITA": "Italian",
    "POL": "Polish",
    "SWE": "Swedish",
    "IRE": "Irish",
}


T = TypeVar("T")


def _batched(items: List[T], size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def write_seo_grandparents(state: SeoWriterState) -> Dict[str, Dict[int, str]]:
    language = state.get("language")
    if not language:
        raise ValueError("Language must be specified for seo_grandparents node")
    
    catalog = state.get("reorganized_catalog", [])

    # Use a dictionary to deduplicate grandparent entries by ID
    # Structure: {grandparent_id: [{"name": str, "description": str}, ...]}
    grandparent_entries: Dict[int, List[Dict[str, str]]] = {}
    for group in catalog:
        gp_id = group.get("grandparent_id")
        products = group.get("products", [])

        # Skip families without any variants
        if not any(prod.get("variants") for prod in products):
            continue

        # If we haven't seen this grandparent ID before, initialize it
        if gp_id not in grandparent_entries:
            grandparent_entries[gp_id] = []

        # Add product info from this group (up to 3 total across all groups with same ID)
        for prod in products:
            if len(grandparent_entries[gp_id]) >= 3:
                break  # Limit to 3 products per grandparent

            main_product = prod.get("main_product", {})
            name = main_product.get("product_name")
            description = main_product.get("product_description", "")

            # Check if we already have this product (by name)
            existing_names = [p["name"] for p in grandparent_entries[gp_id]]
            if name and name not in existing_names:
                grandparent_entries[gp_id].append({
                    "name": name,
                    "description": description[:500] if description else ""  # Limit description length
                })
    
    # Convert to the expected list format with enhanced product info
    entries: List[Tuple[int, List[Dict[str, str]]]] = [
        (gp_id, products) for gp_id, products in grandparent_entries.items()
    ]

    name_results: Dict[int, str] = {}
    desc_results: Dict[int, str] = {}

    if os.getenv("AGENT_TEST_MODE") in {"1", "true", "on", "yes"}:
        for gp_id, _ in entries:
            name_results[gp_id] = f"{language}_NAME_{gp_id}"
            desc_results[gp_id] = f"{language}_DESC_{gp_id}"
        output: Dict[str, Dict[int, str]] = {}
        output[f"parent_grandparent_name_{language}"] = name_results
        output[f"parent_grandparent_description_{language}"] = desc_results
        return output

    llm = ChatOpenAI(model="gpt-5-mini", reasoning_effort="minimal")
    structured_llm = llm.with_structured_output(SeoGrandparentBatchOutput)
    
    lang_name = LANGUAGE_NAMES.get(language, language)

    for batch in _batched(entries, 10):
        system = SEO_GRANDPARENT_PROMPT.format(language=lang_name)
        
        # Create a human message with the enhanced product information
        human_content = "Process the following grandparent entries:\n\n"
        for gp_id, products in batch:
            human_content += f"**Grandparent ID: {gp_id}**\n"
            human_content += "Products in this family:\n"
            for i, product in enumerate(products, 1):
                human_content += f"{i}. **{product['name']}**\n"
                if product['description']:
                    # Clean up the description and limit length
                    desc = product['description'].replace('\n', ' ').strip()
                    if len(desc) > 300:
                        desc = desc[:300] + "..."
                    human_content += f"   Description: {desc}\n"
                human_content += "\n"
            human_content += "---\n\n"
        
        messages = [SystemMessage(content=system), HumanMessage(content=human_content)]
        
        try:
            response = structured_llm.invoke(messages)
            # Process the structured response
            for entry in response.entries:
                gp_id = entry.grandparent_id
                name_results[gp_id] = entry.grandparent_name
                desc_results[gp_id] = entry.grandparent_description
        except Exception as e:
            # Fallback to test mode behavior if structured output fails
            print(f"Structured output failed for language {language}: {e}")
            for gp_id, _ in batch:
                name_results[gp_id] = f"{language}_NAME_{gp_id}"
                desc_results[gp_id] = f"{language}_DESC_{gp_id}"

    output: Dict[str, Dict[int, str]] = {}
    output[f"parent_grandparent_name_{language}"] = name_results
    output[f"parent_grandparent_description_{language}"] = desc_results
    return output


def write_seo_products(state: SeoWriterState) -> Dict[str, Dict[int, SeoProductText]]:
    language = state.get("language")
    if not language:
        raise ValueError("Language must be specified for seo_products node")
    
    catalog = state.get("reorganized_catalog", [])

    # Use a dictionary to deduplicate product entries by ID
    # Structure: {product_id: {"name": str, "description": str, "specifications": str}}
    product_entries: Dict[int, Dict[str, str]] = {}
    fallback_id = 1
    
    for group in catalog:
        products = group.get("products", [])
        for prod in products:
            main = prod.get("main_product", {})
            name = main.get("product_name")
            description = main.get("product_description", "")
            specifications = main.get("product_specifications", "")
            prod_id = (
                main.get("product_id")
                or main.get("id")
                or main.get("row_id")
            )

            # Generate fallback ID if none exists
            if prod_id is None:
                while fallback_id in product_entries:
                    fallback_id += 1
                prod_id = fallback_id
                fallback_id += 1
            
            if name and int(prod_id) not in product_entries:
                product_entries[int(prod_id)] = {
                    "name": name,
                    "description": description,
                    "specifications": specifications
                }
    
    # Convert to the expected list format with enhanced product info
    entries: List[Tuple[int, Dict[str, str]]] = [
        (prod_id, product_info) for prod_id, product_info in product_entries.items()
    ]

    results: Dict[int, SeoProductText] = {}

    if os.getenv("AGENT_TEST_MODE") in {"1", "true", "on", "yes"}:
        for prod_id, _ in entries:
            results[prod_id] = SeoProductText(
                product_id=prod_id,
                name=f"{language}_NAME_{prod_id}",
                short_description=f"{language}_SHORT_{prod_id}",
                description=f"{language}_DESC_{prod_id}",
                bulletpoint_1=f"{language}_BULLET_{prod_id}_1",
                bulletpoint_2=f"{language}_BULLET_{prod_id}_2",
                bulletpoint_3=f"{language}_BULLET_{prod_id}_3",
                bulletpoint_4=f"{language}_BULLET_{prod_id}_4",
                bulletpoint_5=f"{language}_BULLET_{prod_id}_5",
            )
        output: Dict[str, Dict[int, SeoProductText]] = {}
        output[f"product_texts_{language}"] = results
        return output

    llm = ChatOpenAI(model="gpt-5-mini", reasoning_effort="minimal")
    structured_llm = llm.with_structured_output(SeoProductBatchOutput)
    
    lang_name = LANGUAGE_NAMES.get(language, language)

    for batch in _batched(entries, 5):
        system = SEO_PRODUCT_PROMPT.format(language=lang_name)
        
        # Create a human message with the enhanced product information
        human_content = "Process the following product entries:\n\n"
        for prod_id, product_info in batch:
            human_content += f"**Product ID: {prod_id}**\n"
            human_content += f"**Product Name:** {product_info['name']}\n"
            
            if product_info['description']:
                human_content += f"**Description:** {product_info['description']}\n"
            
            if product_info['specifications']:
                human_content += f"**Specifications:** {product_info['specifications']}\n"
            
            human_content += "\n---\n\n"

        messages = [SystemMessage(content=system), HumanMessage(content=human_content)]

        try:
            response = structured_llm.invoke(messages)
            for entry in response.entries:
                results[entry.product_id] = entry
        except Exception as e:
            print(f"Structured output failed for language {language}: {e}")
            for prod_id, _ in batch:
                results[prod_id] = SeoProductText(
                    product_id=prod_id,
                    name=f"{language}_NAME_{prod_id}",
                    short_description=f"{language}_SHORT_{prod_id}",
                    description=f"{language}_DESC_{prod_id}",
                    bulletpoint_1=f"{language}_BULLET_{prod_id}_1",
                    bulletpoint_2=f"{language}_BULLET_{prod_id}_2",
                    bulletpoint_3=f"{language}_BULLET_{prod_id}_3",
                    bulletpoint_4=f"{language}_BULLET_{prod_id}_4",
                    bulletpoint_5=f"{language}_BULLET_{prod_id}_5",
                )

    output: Dict[str, Dict[int, SeoProductText]] = {}
    output[f"product_texts_{language}"] = results
    return output
