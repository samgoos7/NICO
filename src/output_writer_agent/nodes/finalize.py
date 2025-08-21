from output_writer_agent.schemas.models import OverallState
from output_writer_agent.utils.excel_utils import export_products_and_variants_to_excel


def finalize(state: OverallState):
    """Finalize the workflow."""
    status = state.get("status", "complete")
    message = state.get("message", "Processing finished")

    if status != "complete":
        raise ValueError({"status": status, "message": message})

    # Ensure all required fields are present in the final output
    product_groups = state.get("product_groups", {})
    parent_skus = state.get("parent_skus", {})

    reorganized_catalog = state.get("reorganized_catalog", [])
    parent_products = state.get("parent_products", [])
    variant_products = state.get("variant_products", [])
    supplier = state.get("supplier", "output")
    languages = state.get("languages", [])

    seo_output = {}
    for lang in languages:
        seo_output[f"parent_grandparent_name_{lang}"] = state.get(
            f"parent_grandparent_name_{lang}", {}
        )
        seo_output[f"parent_grandparent_description_{lang}"] = state.get(
            f"parent_grandparent_description_{lang}", {}
        )
        seo_output[f"product_texts_{lang}"] = state.get(
            f"product_texts_{lang}", {}
        )

    file_dict = export_products_and_variants_to_excel(
        parent_products,
        variant_products,
        supplier,
        languages,
        reorganized_catalog,
        seo_output,
    )

    return {
        "status": status,
        "message": message,
        "file_dict": file_dict,
    }
