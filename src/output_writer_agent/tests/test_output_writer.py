import os
import asyncio
import base64
from io import BytesIO
import pandas as pd
import pytest

os.environ.setdefault("OPENAI_API_KEY", "test")


def test_output_writer_smoke():
    os.environ.setdefault("AGENT_TEST_MODE", "1")
    from output_writer_agent.graphs.output_writer import output_writer_graph

    family_structure = [
        {
            "grandparent_family": {"id": 1000, "name": "BrandX"},
            "products": [
                {
                    "main_product": {
                        "row_id": 0,
                        "product_name": "Phone X Pro Blue",
                        "brand_name": "BrandX",
                        "sku": "X-PRO-BLU",
                        "ean": "1234567890123",
                        "price": 32.99,
                        "color": "Blue",
                        "size": "L",
                        "product_description": "d",
                        "product_specifications": "s",
                        "images": [],
                        "items_in_packaging": 1,
                    },
                    "variants": [
                        {
                            "sku": "X-PRO-BLU",
                            "ean": "1234567890123",
                            "price": 32.99,
                            "color": "Blue",
                            "size": "L",
                            "product_name": "v",
                            "product_description": "vd",
                            "product_specifications": "vs",
                            "brand_name": "BrandX",
                            "images": [],
                            "row_id": 2,
                            "items_in_packaging": 1,
                        }
                    ],
                    "total_products": 2,
                },
                {
                    "main_product": {
                        "row_id": 1,
                        "product_name": "Phone X Basic",
                        "brand_name": "BrandX",
                        "sku": "X-BASIC",
                        "ean": "3210987654321",
                        "price": 22.99,
                        "color": "Black",
                        "size": "M",
                        "product_description": "d",
                        "product_specifications": "s",
                        "images": [],
                        "items_in_packaging": 1,
                    },
                    "variants": [],
                    "total_products": 1,
                },
            ],
        }
    ]

    brand_catalogue = [
        {
            "name": "BrandX",
            "manufacturer_details": {
                "manufacturer_name": "BrandX Corp",
                "manufacturer_country": "USA",
            },
        }
    ]

    result = asyncio.run(output_writer_graph.ainvoke({
        "family_structure": family_structure,
        "supplier": "BrandX",
        "brand_catalogue": brand_catalogue,
        "languages": ["ENG"],
    }))

    assert result["status"] == "complete"
    assert result["message"] == "Processing finished"
    assert set(result.keys()) == {"status", "message", "file_dict"}

    file_dict = result["file_dict"]
    assert file_dict["file_name"] == "BrandX_output.xlsx"
    assert file_dict["file_type"] == "xlsx"
    content = base64.b64decode(file_dict["content_base64"])

    excel_bytes = BytesIO(content)
    product_df = pd.read_excel(excel_bytes, sheet_name="Product")
    excel_bytes.seek(0)
    variant_df = pd.read_excel(excel_bytes, sheet_name="Variant")

    assert list(product_df.columns) == [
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
        "Parent-Grandparent_Name_ENG",
        "Parent-Grandparent_Description_ENG",
        "Items In Packaging",
        "Name ENG",
        "Short Description ENG",
        "Description ENG",
        "Bulletpoint 1 ENG",
        "Bulletpoint 2 ENG",
        "Bulletpoint 3 ENG",
        "Bulletpoint 4 ENG",
        "Bulletpoint 5 ENG",
    ]
    assert list(variant_df.columns) == ["Code", "SKU", "EAN", "RRP", "Vr Color", "Vr Size"]
    assert product_df.iloc[0]["Code"] == "BRANDX_PHONE_X_PRO_BLUE"
    assert product_df.iloc[0]["Product group"] == "BRANDX"
    assert product_df.iloc[0]["Parent-Grandparent_Description_ENG"] == "ENG_DESC_1000"
    assert product_df.iloc[0]["Name ENG"] == "ENG_NAME_0"
    assert product_df.iloc[0]["Bulletpoint 1 ENG"] == "ENG_BULLET_0_1"
    assert variant_df.iloc[0]["SKU"] == "X-PRO-BLU"
    assert str(variant_df.iloc[0]["EAN"]) == "1234567890123"
    # No file is written to disk; output is provided via base64


def test_output_writer_missing_fields():
    os.environ.setdefault("AGENT_TEST_MODE", "1")
    from output_writer_agent.graphs.output_writer import output_writer_graph

    with pytest.raises(ValueError) as exc:
        asyncio.run(output_writer_graph.ainvoke({}))

    detail = exc.value.args[0]
    assert detail["status"] == "error"
    assert "Missing required fields" in detail["message"]


def test_output_writer_skip_seo():
    os.environ.setdefault("AGENT_TEST_MODE", "1")
    from output_writer_agent.graphs.output_writer import output_writer_graph

    family_structure = [
        {
            "grandparent_family": {"id": 1000, "name": "BrandX"},
            "products": [
                {
                    "main_product": {
                        "row_id": 0,
                        "product_name": "Phone X Pro Blue",
                        "brand_name": "BrandX",
                        "sku": "X-PRO-BLU",
                        "ean": "1234567890123",
                        "price": 32.99,
                        "color": "Blue",
                        "size": "L",
                        "product_description": "d",
                        "product_specifications": "s",
                        "images": [],
                        "items_in_packaging": 1,
                    },
                    "variants": [],
                    "total_products": 1,
                }
            ],
        }
    ]

    brand_catalogue = [{"name": "BrandX", "manufacturer_details": {}}]

    result = asyncio.run(
        output_writer_graph.ainvoke(
            {
                "family_structure": family_structure,
                "supplier": "BrandX",
                "brand_catalogue": brand_catalogue,
                "languages": [],
            }
        )
    )

    assert result["status"] == "complete"
    assert "product_texts_ENG" not in result

    file_dict = result["file_dict"]
    content = base64.b64decode(file_dict["content_base64"])
    product_df = pd.read_excel(BytesIO(content), sheet_name="Product")
    assert "Name ENG" not in list(product_df.columns)