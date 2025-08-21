from __future__ import annotations

from typing import List, Dict, Any, Optional, TypedDict
from typing_extensions import Annotated
from langchain_core.messages import BaseMessage
from pydantic import BaseModel, Field


class InputState(TypedDict):
    analyzed_csv: List[Dict[str, Any]]


class OutputState(TypedDict):
    status: str
    message: str
    family_structure: List[Dict[str, Any]]


class OverallState(TypedDict):
    analyzed_csv: List[Dict[str, Any]]
    # In-memory hierarchical structure during processing
    family_structure: Dict[str, Any]
    # Messages passed to agent (required by ReAct agent)
    messages: List[BaseMessage]
    # Batching
    batch_index: Optional[int]
    next_gp_id: Optional[int]
    has_more: Optional[bool]
    # Remaining steps (required by ReAct agent)
    remaining_steps: Optional[int]
    status: Optional[str]
    message: Optional[str]


# Structured output models for single-LLM categorization
class ProductGroup(BaseModel):
    main_product_id: int = Field(..., description="row_id of the main product")
    variant_ids: List[int] = Field(default_factory=list, description="row_ids of variants")


class GrandparentFamily(BaseModel):
    name: str = Field(..., description="Grandparent family (product line) name")
    description: Optional[str] = Field(default="", description="Optional description")
    products: List[ProductGroup] = Field(default_factory=list, description="Product groups under this family")


class OrganizeStructureModel(BaseModel):
    structure: List[GrandparentFamily] = Field(..., description="Complete hierarchical structure built by the model")


# Validation models for production input checking
class AnalyzedRowModel(BaseModel):
    product_name: Optional[str] = None
    product_description: Optional[str] = None
    product_specifications: Optional[str] = None
    ean: Optional[str] = None
    sku: Optional[str] = None
    price: Optional[float] = None
    brand_name: Optional[str] = None
    images: List[str] = Field(default_factory=list)
    row_id: int
    size: Optional[str] = None
    color: Optional[str] = None
    items_in_packaging: Optional[int] = None


class AnalyzedCSVInputModel(BaseModel):
    analyzed_csv: List[AnalyzedRowModel]


