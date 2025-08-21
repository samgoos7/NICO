from typing import Dict, Any, Optional

from output_writer_agent.schemas.models import OverallState, SeoProductText


def apply_seo_to_products(state: OverallState) -> Dict[str, Any]:
    """Attach SEO outputs to main products and grandparent variants."""
    languages = state.get("languages", [])
    catalog = state.get("reorganized_catalog", [])

    for group in catalog:
        if isinstance(group, dict):
            gp_id = group.get("grandparent_id")
            products = group.get("products", [])
        else:
            gp_id = getattr(group, "grandparent_id", None)
            products = getattr(group, "products", [])
        for product in products:
            if isinstance(product, dict):
                main = product.get("main_product", {})
                variants = product.get("variants")
            else:
                main = getattr(product, "main_product", {})
                variants = getattr(product, "variants", [])
            prod_id = (
                main.get("product_id")
                or main.get("id")
                or main.get("row_id")
            )
            if prod_id is not None:
                for lang in languages:
                    product_texts = state.get(f"product_texts_{lang}", {})
                    seo_text: Optional[SeoProductText] = product_texts.get(int(prod_id))
                    if seo_text:
                        seo_dict = seo_text.model_dump()
                        main.setdefault("seo_texts", {})[lang] = seo_dict
            if variants:
                for lang in languages:
                    gp_names = state.get(f"parent_grandparent_name_{lang}", {})
                    gp_descs = state.get(f"parent_grandparent_description_{lang}", {})
                    if gp_names.get(gp_id):
                        main[f"grandparent_name_{lang}"] = gp_names[gp_id]
                    if gp_descs.get(gp_id):
                        main[f"grandparent_description_{lang}"] = gp_descs[gp_id]
            if isinstance(product, dict):
                product["main_product"] = main
            else:
                product.main_product = main
    return {"reorganized_catalog": catalog}
