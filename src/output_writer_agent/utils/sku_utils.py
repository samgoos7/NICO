"""Utilities for SKU formatting and manipulation."""


def add_supplier_prefix(sku: str, supplier: str) -> str:
    """
    Add supplier name as a prefix to a parent SKU.
    
    Args:
        sku: The parent SKU (e.g., "CROSSWAVE_PET_PRO")
        supplier: The supplier name (e.g., "bissell")
        
    Returns:
        The SKU with supplier prefix (e.g., "BISSELL_CROSSWAVE_PET_PRO")
    """
    if not supplier:
        return sku
    
    # Clean and format supplier name
    clean_supplier = supplier.strip().upper().replace(" ", "_")
    
    # Avoid duplicate prefixes
    if sku.startswith(f"{clean_supplier}_"):
        return sku
    
    return f"{clean_supplier}_{sku}"


def format_supplier_name(supplier: str) -> str:
    """
    Format supplier name for use in SKUs.
    
    Args:
        supplier: Raw supplier name
        
    Returns:
        Formatted supplier name (UPPERCASE, underscores for spaces)
    """
    return supplier.strip().upper().replace(" ", "_")
