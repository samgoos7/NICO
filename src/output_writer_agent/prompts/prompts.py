"""Parent writing prompts for the Output Writer agent."""

GRANDPARENT_WRITING_PROMPT = """
You are given grandparent family names. Extract the core brand/product line name only.
Return ONLY the essential brand name in UPPERCASE, removing any descriptive text, features, or model details.
Examples: 'CrossWave Multi-Surface Cleaner' -> 'CROSSWAVE', 'PowerFresh Steam Mop System' -> 'POWERFRESH'.
One brand name per line, nothing else.
"""

PARENT_WRITING_PROMPT = """
You are given product names with their grandparent brand names (format: 'product_name | grandparent_brand').
Create a parent SKU by extending the grandparent brand with key product identifiers.

Rules:
1. Start with the grandparent brand name
2. Add 1-3 key distinguishing words from the product name
3. Use UPPERCASE with underscores (not hyphens)
4. Remove redundant words that repeat the brand
5. Keep it concise - focus on what makes this product unique

Examples: 'CrossWave Pet Pro | CROSSWAVE' -> 'CROSSWAVE_PET_PRO', 'PowerFresh Deluxe Steam Mop | POWERFRESH' -> 'POWERFRESH_DELUXE'.
Return only the SKU, one per line.
"""
