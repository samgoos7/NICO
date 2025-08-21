"""Node to reorganize the family structure with new product groups and parent SKUs."""

from typing import Dict, List, Any, Optional
from output_writer_agent.schemas.models import (
    OverallState,
    ReorganizedProductGroup,
    ReorganizedProduct,
    ManufacturerDetails,
    ParentProduct,
    VariantProduct,
)


def reorganize_catalog(state: OverallState) -> Dict[str, Any]:
    """
    Reorganize the family structure using the generated product groups and parent SKUs.
    
    This creates a comprehensive catalog that maintains all original product information
    but reorganizes it according to the new naming conventions.
    """
    family_structure = state.get("family_structure", [])
    product_groups = state.get("product_groups", {})
    parent_skus = state.get("parent_skus", {})
    parent_verticals = state.get("parent_verticals", {})
    parent_categories = state.get("parent_categories", {})
    brand_catalogue = state.get("brand_catalogue", [])
    supplier = state.get("supplier", "")
    
    reorganized_catalog: List[ReorganizedProductGroup] = []
    parent_products: List[ParentProduct] = []
    variant_products: List[VariantProduct] = []

    def _format_price(price: Any) -> Optional[str]:
        if price is None:
            return None
        try:
            price_float = float(str(price).replace(",", "."))
        except (ValueError, TypeError):
            return None
        price_str = f"{price_float:.2f}".rstrip("0").rstrip(".")
        return price_str.replace(".", ",")
    
    # Group by grandparent families
    for family in family_structure:
        grandparent = family.get("grandparent_family", {})
        grandparent_id = grandparent.get("id")
        product_group_name = product_groups.get(grandparent_id, "UNKNOWN")
        
        # Create reorganized products for this family
        reorganized_products: List[ReorganizedProduct] = []
        
        for product in family.get("products", []):
            main_product = product.get("main_product", {})
            main_product_row_id = main_product.get("row_id")
            parent_sku = parent_skus.get(main_product_row_id, "UNKNOWN")

            # Match manufacturer details from brand catalogue
            manufacturer_details = None
            brand_name = main_product.get("brand_name")
            if brand_name:
                for entry in brand_catalogue:
                    entry_name = entry.get("name") if isinstance(entry, dict) else entry.name
                    if entry_name == brand_name:
                        details = entry.get("manufacturer_details") if isinstance(entry, dict) else entry.manufacturer_details
                        if details:
                            manufacturer_details = (
                                ManufacturerDetails(**details)
                                if isinstance(details, dict)
                                else details
                            )
                        break

            # Create reorganized product with the new parent SKU and vertical
            vertical = parent_verticals.get(main_product_row_id, "Home, cooking & household")
            cat_info = parent_categories.get(main_product_row_id, {})
            reorganized_product = ReorganizedProduct(
                parent_sku=parent_sku,
                main_product=main_product,
                variants=product.get("variants", []),
                total_products=product.get("total_products", 1),
                vertical=vertical,
                main_category=cat_info.get("main_category"),
                subcategory=cat_info.get("subcategory"),
                label=cat_info.get("label"),
                manufacturer_details=manufacturer_details,
            )
            reorganized_products.append(reorganized_product)

            parent_product = ParentProduct(
                code=parent_sku,
                vertical=vertical,
                brand_name=main_product.get("brand_name"),
                subcategory_2=cat_info.get("subcategory"),
                supplier=supplier,
                manufacturer_address=getattr(manufacturer_details, "manufacturer_address", None),
                manufacturer_postal_code=getattr(manufacturer_details, "manufacturer_postal_code", None),
                manufacturer_name=getattr(manufacturer_details, "manufacturer_name", None),
                url_of_brand=getattr(manufacturer_details, "url_of_brand", None),
                manufacturer_city=getattr(manufacturer_details, "manufacturer_city", None),
                manufacturer_country=getattr(manufacturer_details, "manufacturer_country", None),
                country_of_origin=getattr(manufacturer_details, "country_of_origin", None),
                manufacturer_state_region_or_province=getattr(
                    manufacturer_details, "manufacturer_state_region_or_province", None
                ),
                parent_sku=parent_sku,
                product_group=product_group_name,
                items_in_packaging=main_product.get("items_in_packaging", 1),
            )
            parent_products.append(parent_product)

            variant_products.append(
                VariantProduct(
                    code=parent_sku,
                    sku=main_product.get("sku"),
                    ean=main_product.get("ean"),
                    rrp=_format_price(main_product.get("price")),
                    vr_color=main_product.get("color"),
                    vr_size=main_product.get("size"),
                )
            )

            for var in product.get("variants", []):
                variant_products.append(
                    VariantProduct(
                        code=parent_sku,
                        sku=var.get("sku"),
                        ean=var.get("ean"),
                        rrp=_format_price(var.get("price")),
                        vr_color=var.get("color"),
                        vr_size=var.get("size"),
                    )
                )
        
        # Create the reorganized product group
        if reorganized_products:  # Only add if there are products
            reorganized_group = ReorganizedProductGroup(
                product_group_name=product_group_name,
                grandparent_id=grandparent_id,
                products=reorganized_products
            )
            reorganized_catalog.append(reorganized_group)
    
    return {
        "reorganized_catalog": reorganized_catalog,
        "parent_products": parent_products,
        "variant_products": variant_products,
    }
