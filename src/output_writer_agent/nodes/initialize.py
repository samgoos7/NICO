from pydantic import ValidationError
from output_writer_agent.schemas.models import (
    OverallState,
    BrandCatalogueEntryModel,
    FamilyModel,
)
from typing import Dict, Any


def initialize(state: OverallState) -> Dict[str, Any]:
    """Validate required input values and structure."""
    supplier = state.get("supplier")
    brand_catalogue = state.get("brand_catalogue")
    family_structure = state.get("family_structure")

    missing = []
    if not supplier:
        missing.append("supplier")
    if not brand_catalogue:
        missing.append("brand_catalogue")
    if not family_structure:
        missing.append("family_structure")

    if missing:
        raise ValueError(
            {"status": "error", "message": f"Missing required fields: {', '.join(missing)}"}
        )

    try:
        validated_catalogue = [
            BrandCatalogueEntryModel.model_validate(entry)
            for entry in brand_catalogue
        ]
    except ValidationError as e:
        raise ValueError({"status": "error", "message": f"Invalid brand_catalogue: {e}"})

    try:
        validated_families = [FamilyModel.model_validate(fam) for fam in family_structure]
    except ValidationError as e:
        raise ValueError({"status": "error", "message": f"Invalid family_structure: {e}"})

    return {
        "supplier": supplier,
        "brand_catalogue": [c.model_dump(mode="python") for c in validated_catalogue],
        "family_structure": [f.model_dump(mode="python") for f in validated_families],
    }
