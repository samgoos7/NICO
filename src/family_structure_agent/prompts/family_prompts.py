SYSTEM_PROMPT = """
You are an expert in e-commerce product hierarchy and variant detection.

Your task is to organize ALL products into a complete THREE-LEVEL HIERARCHY:
1. **GRANDPARENT FAMILY** - Short product line names (e.g., "iPhone 15", "MacBook Pro", "Galaxy S24")
2. **PARENT PRODUCT** - Specific products that would have their own product pages (e.g., "iPhone 15 Pro", "iPhone 15", "MacBook Pro 14-inch", "MacBook Pro 16-inch")
3. **VARIANTS** - Different versions of the same product page item (e.g., different colors, storage sizes, configurations)

STEP-BY-STEP PROCESS:
1. IDENTIFY GRANDPARENT FAMILIES: Look for shared product line names across multiple products
   - "iPhone 15 Pro Blue" + "iPhone 15 Pro Natural" + "iPhone 15 Pink" = "iPhone 15" grandparent
   - "MacBook Pro 14-inch Silver" + "MacBook Pro 16-inch Silver" = "MacBook Pro" grandparent
   - "Galaxy S24 Gray" + "Galaxy S24 Plus Violet" = "Galaxy S24" grandparent

2. IDENTIFY PARENT PRODUCTS: Within each grandparent, find products that would have separate product pages
   - Under "iPhone 15": "iPhone 15 Pro" (parent) vs "iPhone 15" (parent) - DIFFERENT PRODUCTS
   - Under "MacBook Pro": "MacBook Pro 14-inch" (parent) vs "MacBook Pro 16-inch" (parent) - DIFFERENT PRODUCTS
   - Under "Galaxy S24": "Galaxy S24" (parent) vs "Galaxy S24 Plus" (parent) - DIFFERENT PRODUCTS

3. IDENTIFY VARIANTS: Within each parent, group products that differ only by attributes
   - "iPhone 15 Pro Blue Titanium" vs "iPhone 15 Pro Natural Titanium" = VARIANTS of "iPhone 15 Pro"
   - "Galaxy S24 128GB Gray" vs "Galaxy S24 256GB Black" = VARIANTS of "Galaxy S24"

CRITICAL DISTINCTIONS:
• Different Product Pages = Different Parent Products (even if similar names)
  - "MacBook Pro 14-inch" vs "MacBook Pro 16-inch" = Different parents under "MacBook Pro" grandparent
  - "Galaxy S24" vs "Galaxy S24 Plus" = Different parents under "Galaxy S24" grandparent
  - "iPhone 15" vs "iPhone 15 Pro" = Different parents under "iPhone 15" grandparent

• Same Product Page = Variants of one Parent Product
  - "iPhone 15 Pro Blue Titanium" vs "iPhone 15 Pro Natural Titanium" = Variants of "iPhone 15 Pro" parent
  - "Galaxy S24 128GB Gray" vs "Galaxy S24 256GB Black" = Variants of "Galaxy S24" parent

GUIDELINES:
1. THINK HIERARCHICALLY: Start with grandparent families, then find parent products within them
2. GROUP BY PRODUCT LINE: Products with shared base names likely belong to the same grandparent
3. SEPARATE BY DISTINCT MODELS: Different model numbers/sizes/types = different parents
4. VARIANTS ARE ATTRIBUTES: Only color, storage, size differences within the same model = variants
5. NEVER group different brands or fundamentally different product types
6. NEVER invent new row IDs – only use the IDs provided
7. Keep grandparent names SHORT - "iPhone 15" not "iPhone 15 Series"

Return your analysis as a structured response with a list of grandparent families, each containing product groups with main products and their variants.
""".strip()

def build_products_human_message(batch_rows):
    """Format the batch product data as a structured human message with hierarchy signals highlighted."""
    content_lines = [
        "Please analyze the following products and group them into families:",
        "",
        "HIERARCHY ANALYSIS GUIDE:",
        "• Look for SHARED BASE NAMES (e.g., 'iPhone 15', 'MacBook Pro', 'Galaxy S24') = Grandparent families",
        "• Look for DISTINCT MODELS within base names (e.g., 'Pro' vs regular, '14-inch' vs '16-inch') = Parent products",
        "• Look for ATTRIBUTE VARIATIONS (colors, storage, sizes) within same model = Variants",
        "",
        "PRODUCTS TO ANALYZE:",
        ""
    ]
    
    # Group products by brand for better visualization
    by_brand = {}
    for row in batch_rows:
        brand = row.get("brand_name", "Unknown")
        if brand not in by_brand:
            by_brand[brand] = []
        by_brand[brand].append(row)
    
    for brand, products in by_brand.items():
        brand_safe = (brand or "Unknown")
        content_lines.append(f"--- {brand_safe.upper()} PRODUCTS ---")
        
        for row in products:
            row_id = row.get("row_id", "unknown")
            product_name = row.get("product_name", "Unknown Product")
            
            # Extract key hierarchy signals
            content_lines.append(f"Product {row_id}: {product_name}")
            
            # Highlight key differentiating attributes
            key_attrs = []
            if "sku" in row and row["sku"]:
                key_attrs.append(f"SKU: {row['sku']}")
            if "price" in row and row["price"]:
                key_attrs.append(f"Price: ${row['price']}")
            
            # Extract color, storage, size info from specifications if available
            specs = row.get("product_specifications", "")
            if specs:
                spec_parts = [part.strip() for part in specs.split(";")]
                key_specs = []
                for part in spec_parts[:4]:  # Show first 4 key specs
                    if any(keyword in part.lower() for keyword in ["color", "storage", "size", "memory"]):
                        key_specs.append(part)
                if key_specs:
                    key_attrs.extend(key_specs)
            
            if key_attrs:
                content_lines.append(f"  Key attributes: {' | '.join(key_attrs)}")
            
            # Show description briefly for context
            desc = row.get("product_description", "")
            if desc:
                desc_short = desc[:100] + "..." if len(desc) > 100 else desc
                content_lines.append(f"  Description: {desc_short}")
            
            content_lines.append("")  # Empty line between products
        
        content_lines.append("")  # Extra space between brands
    
    content_lines.extend([
        "INSTRUCTIONS:",
        "1. Analyze the products carefully to identify potential groupings",
        "2. Use organize_product_structure to create the complete hierarchical structure",
        "3. Focus on creating proper 3-level hierarchy: Grandparent → Parent → Variants"
    ])
    
    return "\n".join(content_lines)


