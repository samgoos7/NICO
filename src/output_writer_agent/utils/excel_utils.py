import base64
from io import BytesIO
import pandas as pd
import re
from typing import Any, Dict, List
from output_writer_agent.schemas.models import (
    ParentProduct,
    VariantProduct,
    ReorganizedProductGroup,
    SeoProductText,
)

def sanitize_excel_content(content: str) -> str:
    """Sanitize content for Excel by removing illegal characters and cleaning HTML."""
    if not content:
        return content
    
    # Remove control characters that are illegal in Excel
    # Keep only printable ASCII characters, spaces, tabs, and newlines
    content = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F-\x9F]', '', content)
    
    # Optional: Convert HTML to plain text for better Excel compatibility
    # Remove HTML tags but keep the content
    content = re.sub(r'<[^>]+>', '', content)
    
    # Clean up extra whitespace
    content = re.sub(r'\s+', ' ', content).strip()
    
    return content

PRODUCT_HEADERS = [
    "Code",
    "Vertical",
    "Brand name",
    "Subcategory 2",
    "Supplier",
    "Manufacturer address",
    "Manufacturer postal code",
    "Manufacturer name",
    "URL of brand",
    "Manufacturer city",
    "Manufacturer country",
    "Country of origin",
    "Manufacturer state, region or province",
    "Parent SKU",
    "Product group",
    "Items In Packaging",
]

VARIANT_HEADERS = ["Code", "SKU", "EAN", "RRP", "Vr Color", "Vr Size"]

PRODUCT_FIELD_MAP = {
    "code": "Code",
    "vertical": "Vertical",
    "brand_name": "Brand name",
    "subcategory_2": "Subcategory 2",
    "supplier": "Supplier",
    "manufacturer_address": "Manufacturer address",
    "manufacturer_postal_code": "Manufacturer postal code",
    "manufacturer_name": "Manufacturer name",
    "url_of_brand": "URL of brand",
    "manufacturer_city": "Manufacturer city",
    "manufacturer_country": "Manufacturer country",
    "country_of_origin": "Country of origin",
    "manufacturer_state_region_or_province": "Manufacturer state, region or province",
    "parent_sku": "Parent SKU",
    "product_group": "Product group",
    "items_in_packaging": "Items In Packaging",
}

VARIANT_FIELD_MAP = {
    "code": "Code",
    "sku": "SKU",
    "ean": "EAN",
    "rrp": "RRP",
    "vr_color": "Vr Color",
    "vr_size": "Vr Size",
}

def export_products_and_variants_to_excel(
    parent_products: List[ParentProduct],
    variant_products: List[VariantProduct],
    supplier: str,
    languages: List[str],
    reorganized_catalog: List[ReorganizedProductGroup],
    seo_output: Dict[str, Dict[int, Any]],
) -> Dict[str, str]:
    """Export parent and variant products to an Excel file as a base64 dictionary."""
    product_df = pd.DataFrame([p.model_dump() for p in parent_products]).rename(
        columns=PRODUCT_FIELD_MAP
    )

    # Build lookup maps for grandparent and product ids
    parent_to_grandparent: Dict[str, int] = {}
    parent_to_product_id: Dict[str, int] = {}
    for group in reorganized_catalog:
        gp_id = group.grandparent_id
        for product in group.products:
            parent_to_grandparent[product.parent_sku] = gp_id
            main = product.main_product
            if isinstance(main, dict):
                pid = main.get("product_id") or main.get("id") or main.get("row_id")
            else:
                pid = (
                    getattr(main, "product_id", None)
                    or getattr(main, "id", None)
                    or getattr(main, "row_id", None)
                )
            if pid is not None:
                parent_to_product_id[product.parent_sku] = int(pid)

    pgp_columns: List[str] = []
    seo_columns: List[str] = []

    # Add parent-grandparent and product SEO columns per language
    for lang in languages:
        name_col = f"Parent-Grandparent_Name_{lang}"
        desc_col = f"Parent-Grandparent_Description_{lang}"
        pgp_columns.extend([name_col, desc_col])
        pgp_names = seo_output.get(f"parent_grandparent_name_{lang}", {})
        pgp_descs = seo_output.get(f"parent_grandparent_description_{lang}", {})
        product_df[name_col] = product_df["Parent SKU"].map(
            lambda sku: sanitize_excel_content(pgp_names.get(parent_to_grandparent.get(sku), ""))
        )
        product_df[desc_col] = product_df["Parent SKU"].map(
            lambda sku: sanitize_excel_content(pgp_descs.get(parent_to_grandparent.get(sku), ""))
        )

        text_col_base = {
            f"Name {lang}": "name",
            f"Short Description {lang}": "short_description",
            f"Description {lang}": "description",
            f"Bulletpoint 1 {lang}": "bulletpoint_1",
            f"Bulletpoint 2 {lang}": "bulletpoint_2",
            f"Bulletpoint 3 {lang}": "bulletpoint_3",
            f"Bulletpoint 4 {lang}": "bulletpoint_4",
            f"Bulletpoint 5 {lang}": "bulletpoint_5",
        }
        seo_columns.extend(list(text_col_base.keys()))

        texts: Dict[int, SeoProductText] = seo_output.get(f"product_texts_{lang}", {})

        def _get_text(sku: str, attr: str):
            pid = parent_to_product_id.get(sku)
            seo_text = texts.get(pid) if pid is not None else None
            content = getattr(seo_text, attr) if seo_text else None
            return sanitize_excel_content(content) if content else None

        for col, attr in text_col_base.items():
            product_df[col] = product_df["Parent SKU"].map(lambda sku, a=attr: _get_text(sku, a))

    # Remove parent-grandparent columns with no values
    for col in pgp_columns[:]:
        if product_df[col].isna().all():
            product_df.drop(columns=[col], inplace=True)
            pgp_columns.remove(col)

    # Determine final column order
    base_headers = PRODUCT_HEADERS.copy()
    insert_idx = base_headers.index("Items In Packaging")
    final_headers = base_headers[:insert_idx] + pgp_columns + [base_headers[insert_idx]] + seo_columns
    product_df = product_df.reindex(columns=final_headers)
    
    # Sanitize all string columns in the product DataFrame
    for col in product_df.columns:
        if product_df[col].dtype == 'object':
            product_df[col] = product_df[col].apply(
                lambda x: sanitize_excel_content(str(x)) if pd.notna(x) and x != '' else x
            )

    variant_rows = [v.model_dump() for v in variant_products]
    variant_df = pd.DataFrame(variant_rows)
    if not variant_df.empty:
        variant_df["ean"] = variant_df["ean"].astype(str)
        # Sanitize all string columns in the variant DataFrame
        for col in variant_df.columns:
            if variant_df[col].dtype == 'object':
                variant_df[col] = variant_df[col].apply(
                    lambda x: sanitize_excel_content(str(x)) if pd.notna(x) and x != '' else x
                )
    variant_df = variant_df.rename(columns=VARIANT_FIELD_MAP).reindex(columns=VARIANT_HEADERS)

    file_name = f"{supplier}_output.xlsx"
    with BytesIO() as buffer:
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            product_df.to_excel(writer, index=False, sheet_name="Product")
            variant_df.to_excel(writer, index=False, sheet_name="Variant")
        content_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")

    return {
        "file_name": file_name,
        "file_type": "xlsx",
        "content_base64": content_base64,
    }
