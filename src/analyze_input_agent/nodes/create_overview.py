import logging
import re
from typing import Any, Dict, List

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI

from analyze_input_agent.schemas.models import OverallState, UnifiedBrandList, UnifiedBrand, ManufacturerDetails, BrandCatalogueEntryModel
from analyze_input_agent.utils.text import normalize_name
from analyze_input_agent.utils.config import is_test_mode
from analyze_input_agent.prompts.row_analysis import UNIFY_BRANDS_SYSTEM, UNIFY_BRANDS_HUMAN

logger = logging.getLogger("analyze_input_simple")

LLM = None
if not is_test_mode():
    LLM = ChatOpenAI(
        model="gpt-5-mini",
        request_timeout=45.0,
        max_retries=3,
        streaming=False,
    )


def unify_brand_names(brand_names: List[str], brand_catalogue: List[Any] | None = None) -> UnifiedBrandList:
    if is_test_mode():
        # Deterministic grouping: each distinct name is its own canonical
        seen: list[str] = []
        for b in brand_names:
            if b and b not in seen:
                seen.append(b)
        return UnifiedBrandList(brands=[UnifiedBrand(canonical_name=b, variants=[b]) for b in seen])
    brand_catalogue_section = ""
    if brand_catalogue:
        lines = []
        for entry in brand_catalogue:
            if hasattr(entry, 'name'):
                name = entry.name
                details = entry.manufacturer_details.model_dump()
            else:
                name = entry.get('name', 'Unknown Brand')
                details = entry.get('manufacturer_details', {})
            lines.append(f"- {name}:")
            for k, v in details.items():
                if v:
                    lines.append(f"    {k}: {v}")
        brand_catalogue_section = "\n".join([
            "Known brands and their details:",
            *lines,
            "",
            "IMPORTANT: When unifying, ALWAYS prioritize and use the exact canonical names from this catalogue if ANY input names are similar or variants of these brands.",
            "The catalogue brands are the authoritative source - prefer them over any variations found in the data.",
        ])
    if not brand_names:
        return UnifiedBrandList(brands=[])

    system_prompt = UNIFY_BRANDS_SYSTEM.format(brand_catalogue_section=brand_catalogue_section)
    human_prompt = UNIFY_BRANDS_HUMAN.format(brand_list=json_dumps_safe(brand_names))

    messages = [SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)]
    unified_brands = LLM.with_structured_output(UnifiedBrandList).with_config({"tags": ["langsmith:nostream"]}).invoke(messages)
    return unified_brands


def json_dumps_safe(value: Any) -> str:
    try:
        import json
        return json.dumps(value, indent=2)
    except Exception:
        return str(value)


def create_overview(state: OverallState) -> OverallState:  # type: ignore[override]
    analyzed_rows_all = state.get("analyzed_csv", [])

    slug_regex = re.compile(r"^[a-z0-9]+(?:[-_][a-z0-9]+)+$")

    def _is_trivial(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, (int, float)):
            return value == 0 or value == 0.0
        if isinstance(value, str):
            s = value.strip()
            return s == "" or bool(slug_regex.fullmatch(s.lower()))
        return False

    def is_image_only_row(r: Dict[str, Any]) -> bool:
        if not r.get("images"):
            return False
        no_desc_specs = not r.get("product_description") and not r.get("product_specifications")
        return (
            no_desc_specs and
            _is_trivial(r.get("product_name")) and
            _is_trivial(r.get("price")) and
            _is_trivial(r.get("sku")) and
            _is_trivial(r.get("ean")) and
            _is_trivial(r.get("brand_name"))
        )

    product_rows = [row for row in analyzed_rows_all if not is_image_only_row(row)]
    total_rows = len(product_rows)

    if total_rows == 0:
        overview = {
            "total_rows": 0,
            "rows_with_sku": 0,
            "rows_with_ean": 0,
            "rows_with_price": 0,
            "rows_with_brand_name": 0,
            "completeness_percentage": 0,
            "brand_names": [],
            "brand_unification": {},
            "incomplete_rows_count": 0,
        }
        return {"csv_overview": overview, "brand_catalogue": []}

    rows_with_sku = 0
    rows_with_ean = 0
    rows_with_price = 0
    rows_with_brand_name = 0
    all_brands = set()
    brand_manufacturer_details: Dict[str, Dict[str, Any]] = {}

    for row in product_rows:
        has_sku = any(row.get(f) for f in ["parent_sku", "child_sku", "sku", "SKU", "article_number", "product_code"])
        if has_sku:
            rows_with_sku += 1
        has_ean = any(row.get(f) for f in ["ean", "EAN", "barcode", "upc", "gtin"])
        if has_ean:
            rows_with_ean += 1
        has_price = any(row.get(f) for f in ["price", "rrp", "msrp", "retail_price", "wholesale_price", "cost"])
        if has_price:
            rows_with_price += 1

        brand_name = None
        for brand_field in ["brand_name", "brand", "manufacturer", "supplier"]:
            if row.get(brand_field):
                brand_name = row.get(brand_field)
                break
        if brand_name:
            rows_with_brand_name += 1
            all_brands.add(brand_name)
            manufacturer_details = {
                "manufacturer_address": row.get("manufacturer_address", ""),
                "manufacturer_postal_code": row.get("manufacturer_postal_code", ""),
                "manufacturer_name": row.get("manufacturer_name", brand_name),
                "url_of_brand": row.get("url_of_brand", ""),
                "manufacturer_city": row.get("manufacturer_city", ""),
                "manufacturer_country": row.get("manufacturer_country", ""),
                "country_of_origin": row.get("country_of_origin", ""),
                "manufacturer_state_region_or_province": row.get("manufacturer_state_region_or_province", ""),
            }
            if brand_name not in brand_manufacturer_details:
                brand_manufacturer_details[brand_name] = manufacturer_details
            else:
                for key, value in manufacturer_details.items():
                    if value and not brand_manufacturer_details[brand_name][key]:
                        brand_manufacturer_details[brand_name][key] = value

    unified_brands = unify_brand_names(list(all_brands), state.get('brand_catalogue'))

    brand_catalogue = state.get("brand_catalogue") or []
    brand_names_list: List[BrandCatalogueEntryModel] = []

    for unified_brand in unified_brands.brands:
        canonical_name = unified_brand.canonical_name
        combined_details: Dict[str, Any] = {}

        catalogue_match = None
        if brand_catalogue:
            for variant in unified_brand.variants:
                for entry in brand_catalogue:
                    catalogue_name = entry.name if hasattr(entry, 'name') else entry.get('name')
                    if catalogue_name and normalize_name(catalogue_name) == normalize_name(variant):
                        catalogue_match = entry
                        break
                if catalogue_match:
                    break
            if not catalogue_match:
                for entry in brand_catalogue:
                    catalogue_name = entry.name if hasattr(entry, 'name') else entry.get('name')
                    if catalogue_name and normalize_name(catalogue_name) == normalize_name(canonical_name):
                        catalogue_match = entry
                        break

        if catalogue_match:
            canonical_name = catalogue_match.name if hasattr(catalogue_match, 'name') else catalogue_match.get('name')
            if hasattr(catalogue_match, 'manufacturer_details'):
                combined_details = catalogue_match.manufacturer_details.model_dump().copy()
            else:
                combined_details = catalogue_match.get('manufacturer_details', {}).copy()
            logger.info(f"Prioritizing catalogue brand: {canonical_name} for variants {unified_brand.variants}")

        for variant in unified_brand.variants:
            if variant in brand_manufacturer_details:
                for key, value in brand_manufacturer_details[variant].items():
                    if value and not combined_details.get(key):
                        if key != "manufacturer_name" or not catalogue_match:
                            combined_details[key] = value

        filtered_details = {k: v for k, v in combined_details.items() if v}
        manufacturer_details = ManufacturerDetails(**filtered_details)
        brand_entry = BrandCatalogueEntryModel(
            name=canonical_name,
            manufacturer_details=manufacturer_details,
        )
        brand_names_list.append(brand_entry)

    variant_to_canonical: Dict[str, str] = {}
    for unified_brand in unified_brands.brands:
        canonical_name = unified_brand.canonical_name
        if brand_catalogue:
            for variant in unified_brand.variants:
                for entry in brand_catalogue:
                    entry_name = entry.name if hasattr(entry, 'name') else entry.get('name')
                    if entry_name and normalize_name(entry_name) == normalize_name(variant):
                        canonical_name = entry_name
                        break
                if canonical_name != unified_brand.canonical_name:
                    break
        for variant in unified_brand.variants:
            variant_to_canonical[normalize_name(variant)] = canonical_name
        variant_to_canonical[normalize_name(canonical_name)] = canonical_name

    updated_analyzed_csv: List[Dict[str, Any]] = []
    for row in analyzed_rows_all:
        updated_row = row.copy()
        brand_str = None
        for brand_field in ["brand_name", "brand", "manufacturer", "supplier"]:
            if row.get(brand_field):
                brand_str = row.get(brand_field)
                break
        if brand_str:
            norm = normalize_name(str(brand_str))
            if norm in variant_to_canonical:
                canonical_brand = variant_to_canonical[norm]
                updated_row["brand_name"] = canonical_brand
        updated_analyzed_csv.append(updated_row)

    completeness = (
        (rows_with_sku + rows_with_ean + rows_with_price + rows_with_brand_name) /
        (total_rows * 4)
    ) * 100

    incomplete_rows_count = 0
    for row in product_rows:
        missing_ean = not any(row.get(f) for f in ["ean", "EAN", "barcode", "upc", "gtin"])
        missing_price = not any(row.get(f) for f in ["price", "rrp", "msrp", "retail_price", "wholesale_price", "cost"])
        missing_brand = not any(row.get(f) for f in ["brand_name", "brand", "manufacturer", "supplier"])
        missing_sku = not any(row.get(f) for f in ["parent_sku", "child_sku", "sku", "SKU", "article_number", "product_code"])
        if missing_ean or missing_price or missing_brand or missing_sku:
            incomplete_rows_count += 1

    overview = {
        "total_rows": total_rows,
        "rows_with_sku": rows_with_sku,
        "rows_with_ean": rows_with_ean,
        "rows_with_price": rows_with_price,
        "rows_with_brand_name": rows_with_brand_name,
        "completeness_percentage": round(completeness, 2),
        "sku_percentage": round((rows_with_sku / total_rows) * 100, 2) if total_rows > 0 else 0,
        "ean_percentage": round((rows_with_ean / total_rows) * 100, 2) if total_rows > 0 else 0,
        "price_percentage": round((rows_with_price / total_rows) * 100, 2) if total_rows > 0 else 0,
        "brand_name_percentage": round((rows_with_brand_name / total_rows) * 100, 2) if total_rows > 0 else 0,
        "brand_names": [entry.model_dump() for entry in brand_names_list],
        "brand_unification": {brand.canonical_name: brand.variants for brand in unified_brands.brands},
        "incomplete_rows_count": incomplete_rows_count,
    }

    unified_brand_choices = [b.canonical_name for b in unified_brands.brands]
    unified_brand_variants = {b.canonical_name: b.variants for b in unified_brands.brands}

    return {
        "csv_overview": overview,
        "brand_catalogue": brand_names_list,
        "analyzed_csv": updated_analyzed_csv,
        "unified_brand_choices": unified_brand_choices,
        "unified_brand_variants": unified_brand_variants,
    }


