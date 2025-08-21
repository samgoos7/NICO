import os
import asyncio

def test_seo_writer_smoke():
    os.environ.setdefault("AGENT_TEST_MODE", "1")
    from output_writer_agent.graphs.seo_writer import seo_writer_graph

    # Test case 1: No variants (grandparent processing should be skipped)
    reorganized_catalog_no_variants = [
        {
            "product_group_name": "Group1",
            "grandparent_id": 1000,
            "products": [
                {"main_product": {"product_name": "ProdA"}, "variants": []},
                {"main_product": {"product_name": "ProdB"}, "variants": []},
            ],
        }
    ]
    
    # Test case 2: With variants (grandparent processing should happen)
    reorganized_catalog_with_variants = [
        {
            "product_group_name": "Group1",
            "grandparent_id": 1000,
            "products": [
                {
                    "main_product": {"product_name": "ProdA"}, 
                    "variants": [{"sku": "PROD-A-RED", "color": "Red"}]
                },
                {"main_product": {"product_name": "ProdB"}, "variants": []},
            ],
        }
    ]

    # Test 1: No variants - grandparent processing should be skipped
    result_no_variants = asyncio.run(
        seo_writer_graph.ainvoke(
            {"languages": ["ENG", "NL"], "reorganized_catalog": reorganized_catalog_no_variants}
        )
    )

    # When no variants exist, grandparent dictionaries should be empty
    assert result_no_variants["parent_grandparent_name_ENG"] == {}
    assert result_no_variants["parent_grandparent_description_NL"] == {}
    # But product processing should still happen
    assert result_no_variants["product_texts_ENG"][1].name == "ENG_NAME_1"
    assert result_no_variants["product_texts_NL"][2].bulletpoint_1 == "NL_BULLET_2_1"

    # Test 2: With variants - grandparent processing should happen
    result_with_variants = asyncio.run(
        seo_writer_graph.ainvoke(
            {"languages": ["ENG", "NL"], "reorganized_catalog": reorganized_catalog_with_variants}
        )
    )

    # When variants exist, grandparent processing should generate content
    assert result_with_variants["parent_grandparent_name_ENG"][1000] == "ENG_NAME_1000"
    assert result_with_variants["parent_grandparent_description_NL"][1000] == "NL_DESC_1000"
    # And product processing should still happen
    assert result_with_variants["product_texts_ENG"][1].name == "ENG_NAME_1"
    assert result_with_variants["product_texts_NL"][2].bulletpoint_1 == "NL_BULLET_2_1"

    # Test 3: Mixed variants across families
    reorganized_catalog_mixed = [
        {
            "product_group_name": "Group1",
            "grandparent_id": 1000,
            "products": [
                {
                    "main_product": {"product_name": "ProdA"},
                    "variants": [{"sku": "A1"}],
                }
            ],
        },
        {
            "product_group_name": "Group2",
            "grandparent_id": 2000,
            "products": [
                {"main_product": {"product_name": "ProdB"}, "variants": []},
            ],
        },
    ]

    result_mixed = asyncio.run(
        seo_writer_graph.ainvoke(
            {"languages": ["ENG"], "reorganized_catalog": reorganized_catalog_mixed}
        )
    )

    assert 1000 in result_mixed["parent_grandparent_name_ENG"]
    assert 2000 not in result_mixed["parent_grandparent_name_ENG"]
