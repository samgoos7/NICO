from typing import List, Dict, Any, TypedDict, Annotated, Optional, Literal
from typing import Any, Dict, List, Optional, Literal, Annotated, TypedDict
from typing_extensions import NotRequired
from pydantic import BaseModel, Field
import operator


class ManufacturerDetails(BaseModel):
    """Manufacturer details for a brand."""
    manufacturer_address: Optional[str] = Field(None, description="Manufacturer address")
    manufacturer_postal_code: Optional[str] = Field(None, description="Manufacturer postal code")
    manufacturer_name: Optional[str] = Field(None, description="Manufacturer name")
    url_of_brand: Optional[str] = Field(None, description="Brand website URL")
    manufacturer_city: Optional[str] = Field(None, description="Manufacturer city")
    manufacturer_country: Optional[str] = Field(None, description="Manufacturer country")
    country_of_origin: Optional[str] = Field(None, description="Country of origin")
    manufacturer_state_region_or_province: Optional[str] = Field(
        None, description="Manufacturer state/region/province"
    )


class BrandCatalogueEntryModel(BaseModel):
    """A brand entry with associated manufacturer details."""
    name: str = Field(description="The canonical brand name")
    manufacturer_details: ManufacturerDetails = Field(
        default_factory=ManufacturerDetails,
        description="Manufacturer details for this brand",
    )


# --- Family structure models ---

class ProductDetailsModel(BaseModel):
    """Details for a product within a family."""
    product_name: str
    product_description: str
    product_specifications: str
    ean: str
    sku: str
    price: float
    brand_name: str
    images: List[str]
    row_id: int
    size: str
    color: str
    items_in_packaging: int

    model_config = {"extra": "allow"}


class FamilyProductModel(BaseModel):
    """A main product with its variants and count."""
    main_product: ProductDetailsModel
    variants: List[ProductDetailsModel]
    total_products: int

    model_config = {"extra": "allow"}


class GrandparentFamilyModel(BaseModel):
    """Grandparent family grouping products."""
    id: int
    name: str

    model_config = {"extra": "allow"}


class FamilyModel(BaseModel):
    """Validated family structure entry."""
    grandparent_family: GrandparentFamilyModel
    products: List[FamilyProductModel]

    model_config = {"extra": "allow"}


class InputModel(BaseModel):
    """Input for the output writer agent."""
    family_structure: Optional[List[Dict[str, Any]]] = None
    supplier: Optional[str] = None
    brand_catalogue: Optional[List[Dict[str, Any]]] = None
    languages: List[Literal["NL", "ENG", "FR", "GER", "ESP", "ITA", "POL", "SWE", "IRE"]] = Field(
        default_factory=list,
        description="Languages to generate SEO content for",
    )


class VerticalClassification(BaseModel):
    """Model for LLM structured output to classify product vertical."""
    vertical: Literal[
        "Beauty & care",
        "Home, cooking & household",
        "Computer & Electronics",
        "Toys, hobbies & parties",
        "Jewelry",
        "Sports, outdoor & travel",
        "DIY, garden & pets",
        "Office & School",
        "Lighting",
        "Clothing, Shoes & Accessories",
        "Fashion",
        "Car, motorcycle & bicycle",
        "Music, Film & Games",
    ]


class SeoGrandparentEntry(BaseModel):
    """Model for a single SEO grandparent entry with name and description."""
    grandparent_id: int = Field(description="The grandparent ID")
    grandparent_name: str = Field(description="Concise grandparent product group name (max 250 characters)")
    grandparent_description: str = Field(description="Full HTML product description for the product family/collection")


class SeoGrandparentBatchOutput(BaseModel):
    """Model for LLM structured output containing multiple SEO grandparent entries."""
    entries: List[SeoGrandparentEntry] = Field(description="List of SEO grandparent entries")


class SeoProductText(BaseModel):
    """Structured SEO content for a single product."""
    product_id: int = Field(description="The product ID")
    name: str = Field(description="SEO-optimized product title (max 70 characters)")
    short_description: str = Field(
        description="Short product description for meta description (max 160 characters)"
    )
    description: str = Field(
        description="Full HTML product description with proper formatting"
    )
    bulletpoint_1: str = Field(description="Main feature & primary benefit in plain text (max 250 characters)")
    bulletpoint_2: str = Field(description="Secondary features and benefits in plain text (max 250 characters)")
    bulletpoint_3: str = Field(description="Quality & durability in plain text (max 250 characters)")
    bulletpoint_4: str = Field(description="Versatility or multiple uses in plain text (max 250 characters)")
    bulletpoint_5: str = Field(description="Brand information in plain text (max 250 characters)")


class SeoProductBatchOutput(BaseModel):
    """Model for LLM structured output containing multiple SEO product entries."""
    entries: List[SeoProductText] = Field(description="List of SEO product texts")


class BatchVerticalClassification(BaseModel):
    """Model for LLM structured output to classify multiple product verticals in a batch."""
    verticals: List[Literal[
        "Beauty & care",
        "Home, cooking & household",
        "Computer & Electronics",
        "Toys, hobbies & parties",
        "Jewelry",
        "Sports, outdoor & travel",
        "DIY, garden & pets",
        "Office & School",
        "Lighting",
        "Clothing, Shoes & Accessories",
        "Fashion",
        "Car, motorcycle & bicycle",
        "Music, Film & Games",
    ]]


class ParentProduct(BaseModel):
    """A parent product ready for export."""
    code: str = Field(description="Parent SKU code")
    vertical: Optional[Literal[
        "Beauty & care",
        "Home, cooking & household",
        "Computer & Electronics",
        "Toys, hobbies & parties",
        "Jewelry",
        "Sports, outdoor & travel",
        "DIY, garden & pets",
        "Office & School",
        "Lighting",
        "Clothing, Shoes & Accessories",
        "Fashion",
        "Car, motorcycle & bicycle",
        "Music, Film & Games",
    ]] = None
    brand_name: Optional[str] = None
    subcategory_2: Optional[str] = Field(
        default=None, description="Subcategory 2 from subcategory selector"
    )
    supplier: Optional[str] = None
    manufacturer_address: Optional[str] = None
    manufacturer_postal_code: Optional[str] = None
    manufacturer_name: Optional[str] = None
    url_of_brand: Optional[str] = None
    manufacturer_city: Optional[str] = None
    manufacturer_country: Optional[str] = None
    country_of_origin: Optional[str] = None
    manufacturer_state_region_or_province: Optional[str] = None
    parent_sku: str = Field(description="Parent SKU (duplicate of code)")
    product_group: Optional[str] = None
    items_in_packaging: Optional[int] = None


class VariantProduct(BaseModel):
    """A variant product ready for export."""
    code: str = Field(description="Parent SKU this variant belongs to")
    sku: Optional[str] = Field(None, description="Variant SKU")
    ean: Optional[str] = Field(None, description="EAN for the variant")
    rrp: Optional[str] = Field(
        None, description="Recommended retail price with comma decimals"
    )
    vr_color: Optional[str] = Field(None, description="Variant color")
    vr_size: Optional[str] = Field(None, description="Variant size")


class ReorganizedProduct(BaseModel):
    """A product with its main product and variants under a parent SKU."""
    parent_sku: str
    main_product: Dict[str, Any]
    variants: List[Dict[str, Any]]
    total_products: int
    vertical: Optional[Literal[
        "Beauty & care",
        "Home, cooking & household",
        "Computer & Electronics",
        "Toys, hobbies & parties",
        "Jewelry",
        "Sports, outdoor & travel",
        "DIY, garden & pets",
        "Office & School",
        "Lighting",
        "Clothing, Shoes & Accessories",
        "Fashion",
        "Car, motorcycle & bicycle",
        "Music, Film & Games",
    ]] = None
    main_category: Optional[str] = None
    subcategory: Optional[str] = None
    label: Optional[str] = None
    manufacturer_details: Optional[ManufacturerDetails] = None


class ReorganizedProductGroup(BaseModel):
    """A product group with its products organized under parent SKUs."""
    product_group_name: str
    grandparent_id: int
    products: List[ReorganizedProduct]


# Reducer for merging dict fields
DictMerge = Annotated[Dict[int, str], operator.or_]
NestedDictMerge = Annotated[Dict[int, Dict[str, str]], operator.or_]
# Reducer for merging list fields
ListMerge = Annotated[List[ReorganizedProductGroup], operator.add]
ParentProductList = Annotated[List[ParentProduct], operator.add]
VariantProductList = Annotated[List[VariantProduct], operator.add]


class OverallState(TypedDict, total=False):
    """State tracked across the graph."""
    family_structure: List[Dict[str, Any]]
    supplier: str
    brand_catalogue: Optional[List[BrandCatalogueEntryModel]]
    languages: List[Literal["NL", "ENG", "FR", "GER", "ESP", "ITA", "POL", "SWE", "IRE"]]
    product_groups: DictMerge
    parent_skus: DictMerge
    parent_verticals: DictMerge
    parent_categories: NestedDictMerge
    reorganized_catalog: List[ReorganizedProductGroup]
    parent_products: ParentProductList
    variant_products: VariantProductList
    status: NotRequired[str]
    message: NotRequired[str]
    parent_grandparent_name_NL: Dict[int, str]
    parent_grandparent_description_NL: Dict[int, str]
    parent_grandparent_name_ENG: Dict[int, str]
    parent_grandparent_description_ENG: Dict[int, str]
    parent_grandparent_name_FR: Dict[int, str]
    parent_grandparent_description_FR: Dict[int, str]
    parent_grandparent_name_GER: Dict[int, str]
    parent_grandparent_description_GER: Dict[int, str]
    parent_grandparent_name_ESP: Dict[int, str]
    parent_grandparent_description_ESP: Dict[int, str]
    parent_grandparent_name_ITA: Dict[int, str]
    parent_grandparent_description_ITA: Dict[int, str]
    parent_grandparent_name_POL: Dict[int, str]
    parent_grandparent_description_POL: Dict[int, str]
    parent_grandparent_name_SWE: Dict[int, str]
    parent_grandparent_description_SWE: Dict[int, str]
    parent_grandparent_name_IRE: Dict[int, str]
    parent_grandparent_description_IRE: Dict[int, str]
    product_texts_NL: Dict[int, SeoProductText]
    product_texts_ENG: Dict[int, SeoProductText]
    product_texts_FR: Dict[int, SeoProductText]
    product_texts_GER: Dict[int, SeoProductText]
    product_texts_ESP: Dict[int, SeoProductText]
    product_texts_ITA: Dict[int, SeoProductText]
    product_texts_POL: Dict[int, SeoProductText]
    product_texts_SWE: Dict[int, SeoProductText]
    product_texts_IRE: Dict[int, SeoProductText]


class SeoWriterInput(BaseModel):
    """Input for the SEO writer graph."""
    languages: List[Literal["NL", "ENG", "FR", "GER", "ESP", "ITA", "POL", "SWE", "IRE"]]
    reorganized_catalog: List[ReorganizedProductGroup]


class SeoWriterOutput(BaseModel):
    """Output of the SEO writer graph with language-specific fields."""
    parent_grandparent_name_NL: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_description_NL: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_name_ENG: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_description_ENG: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_name_FR: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_description_FR: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_name_GER: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_description_GER: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_name_ESP: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_description_ESP: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_name_ITA: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_description_ITA: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_name_POL: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_description_POL: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_name_SWE: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_description_SWE: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_name_IRE: Dict[int, str] = Field(default_factory=dict)
    parent_grandparent_description_IRE: Dict[int, str] = Field(default_factory=dict)
    product_texts_NL: Dict[int, SeoProductText] = Field(default_factory=dict)
    product_texts_ENG: Dict[int, SeoProductText] = Field(default_factory=dict)
    product_texts_FR: Dict[int, SeoProductText] = Field(default_factory=dict)
    product_texts_GER: Dict[int, SeoProductText] = Field(default_factory=dict)
    product_texts_ESP: Dict[int, SeoProductText] = Field(default_factory=dict)
    product_texts_ITA: Dict[int, SeoProductText] = Field(default_factory=dict)
    product_texts_POL: Dict[int, SeoProductText] = Field(default_factory=dict)
    product_texts_SWE: Dict[int, SeoProductText] = Field(default_factory=dict)
    product_texts_IRE: Dict[int, SeoProductText] = Field(default_factory=dict)


class SeoWriterState(TypedDict, total=False):
    """State for the SEO writer graph."""
    languages: List[Literal["NL", "ENG", "FR", "GER", "ESP", "ITA", "POL", "SWE", "IRE"]]
    reorganized_catalog: List[ReorganizedProductGroup]
    language: NotRequired[Literal["NL", "ENG", "FR", "GER", "ESP", "ITA", "POL", "SWE", "IRE"]]
    parent_grandparent_name_NL: Dict[int, str]
    parent_grandparent_description_NL: Dict[int, str]
    parent_grandparent_name_ENG: Dict[int, str]
    parent_grandparent_description_ENG: Dict[int, str]
    parent_grandparent_name_FR: Dict[int, str]
    parent_grandparent_description_FR: Dict[int, str]
    parent_grandparent_name_GER: Dict[int, str]
    parent_grandparent_description_GER: Dict[int, str]
    parent_grandparent_name_ESP: Dict[int, str]
    parent_grandparent_description_ESP: Dict[int, str]
    parent_grandparent_name_ITA: Dict[int, str]
    parent_grandparent_description_ITA: Dict[int, str]
    parent_grandparent_name_POL: Dict[int, str]
    parent_grandparent_description_POL: Dict[int, str]
    parent_grandparent_name_SWE: Dict[int, str]
    parent_grandparent_description_SWE: Dict[int, str]
    parent_grandparent_name_IRE: Dict[int, str]
    parent_grandparent_description_IRE: Dict[int, str]
    product_texts_NL: Dict[int, SeoProductText]
    product_texts_ENG: Dict[int, SeoProductText]
    product_texts_FR: Dict[int, SeoProductText]
    product_texts_GER: Dict[int, SeoProductText]
    product_texts_ESP: Dict[int, SeoProductText]
    product_texts_ITA: Dict[int, SeoProductText]
    product_texts_POL: Dict[int, SeoProductText]
    product_texts_SWE: Dict[int, SeoProductText]
    product_texts_IRE: Dict[int, SeoProductText]


class FileDict(BaseModel):
    """Representation of an exported file."""
    file_name: str
    file_type: str
    content_base64: str


class OutputModel(BaseModel):
    """Output of the output writer agent."""
    status: str
    message: str
    file_dict: FileDict
