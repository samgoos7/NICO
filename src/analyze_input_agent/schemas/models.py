from __future__ import annotations

from typing import Optional, List, Dict, Any, TypedDict, Literal
from typing_extensions import Annotated
from pydantic import BaseModel, Field
from analyze_input_agent.utils.reducers import analyzed_rows_reducer, dict_last_reducer


class ManufacturerDetails(BaseModel):
    manufacturer_address: Optional[str] = Field(None, description="Manufacturer address")
    manufacturer_postal_code: Optional[str] = Field(None, description="Manufacturer postal code")
    manufacturer_name: Optional[str] = Field(None, description="Manufacturer name")
    url_of_brand: Optional[str] = Field(None, description="Brand website URL")
    manufacturer_city: Optional[str] = Field(None, description="Manufacturer city")
    manufacturer_country: Optional[str] = Field(None, description="Manufacturer country")
    country_of_origin: Optional[str] = Field(None, description="Country of origin")
    manufacturer_state_region_or_province: Optional[str] = Field(None, description="Manufacturer state/region/province")


class BrandCatalogueEntryModel(BaseModel):
    name: str = Field(description="The canonical brand name")
    manufacturer_details: ManufacturerDetails = Field(default_factory=ManufacturerDetails, description="Manufacturer details for this brand")


class UnifiedBrand(BaseModel):
    canonical_name: str = Field(description="The standardized, official name to use for this brand")
    variants: List[str] = Field(description="All variant spellings found in the data")


class UnifiedBrandList(BaseModel):
    brands: List[UnifiedBrand] = Field(description="List of unified brands")


class RowDescription(BaseModel):
    product_name: Optional[str] = Field(None, description="Product name")
    product_description: Optional[str] = Field(None, description="Product description")
    product_specifications: Optional[str] = Field(None, description="Product specifications")
    ean: Optional[str] = Field(None, description="EAN code")
    sku: Optional[str] = Field(None, description="SKU code")
    price: Optional[float] = Field(None, description="Price")
    brand_name: Optional[str] = Field(None, description="Brand name")
    images: List[str] = Field(default_factory=list, description="List of image URLs")
    image_only: bool = Field(False, description="Indicates if row only contains images")
    row_id: Optional[int] = Field(None, description="Row identifier")
    items_in_packaging: Optional[int] = Field(
        None, description="Number of items included in the packaging"
    )
    color: Optional[
        Literal[
            "Blue",
            "Yellow",
            "Green",
            "Black",
            "White",
            "Orange",
            "Purple",
            "Pink",
            "Grey",
            "Brown",
            "Beige",
            "Turquoise",
            "Mint green",
            "Navy blue",
            "Olive green",
            "Gold",
            "Silver",
            "Bronze",
            "Multicolored",
            "Anthracite",
            "Chrome",
        ]
    ] = Field(
        None,
        description="The detected color from the row, or None if no color is present.",
    )
    size: Optional[str] = Field(
        None, description="Size information about the product. This can be clothing sizes (S, M, L, XL, 42, etc.), dimensions (30x40cm), volume (10L), or any other size-related information. Format consistently: clothing sizes as S/M/L/42, dimensions as 30x40cm, volume as 10L, weight as 5.6kg, multiple values separated by semicolons, or null if none."
    )


class BatchRowOutput(BaseModel):
    """Batch output for multiple row descriptions."""
    rows: List[RowDescription] = Field(description="List of analyzed row descriptions")


class BrandPick(BaseModel):
    """Brand selection for a single product."""
    choice: Optional[str] = Field(None, description="Selected brand name from unified options, or null if none match")


class BatchBrandOutput(BaseModel):
    """Batch output for brand selections."""
    brands: List[BrandPick] = Field(description="List of brand picks for each product")


class InputState(TypedDict):
    file_path: Optional[str]
    file_dict: Optional[Dict[str, Any]]
    supplier_name: str
    number_of_rows: Optional[int]
    delimiter: Optional[str]
    brand_catalogue: Optional[List[BrandCatalogueEntryModel]]


class OutputState(TypedDict):
    status: str
    message: str
    analyzed_csv: List[Dict[str, Any]]
    missing_values: Optional[List[Dict[str, Any]]]
    brand_catalogue: Optional[List[BrandCatalogueEntryModel]]


class OverallState(TypedDict):
    file_path: Optional[str]
    file_dict: Optional[Dict[str, Any]]
    supplier_name: str
    number_of_rows: Optional[int]
    delimiter: Optional[str]
    brand_catalogue: Optional[List[BrandCatalogueEntryModel]]

    processed_rows: List[Dict[str, Any]]
    analyzed_csv: Annotated[List[Dict[str, Any]], analyzed_rows_reducer]
    rows: Optional[List[Dict[str, Any]]]
    unified_brand_choices: Optional[List[str]]
    unified_brand_variants: Optional[Dict[str, List[str]]]
    # Batching helpers
    batch_index: Optional[int]
    has_more_batches: Optional[bool]
    # Brand inference batching helpers
    brand_batch_index: Optional[int]
    brand_has_more_batches: Optional[bool]

    status: Optional[str]
    message: Optional[str]
    missing_values: Optional[List[Dict[str, Any]]]
    csv_overview: Annotated[Optional[Dict[str, Any]], dict_last_reducer]


