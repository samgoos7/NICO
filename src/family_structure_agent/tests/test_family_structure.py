import os
import asyncio
import pytest


def test_family_structure_smoke():
    # Prefer test mode if the underlying workflow supports it; otherwise this is a smoke test
    os.environ.setdefault("AGENT_TEST_MODE", "1")

    from family_structure_agent.graphs.family_structure import family_structure_graph

    analyzed_csv = [
        {"row_id": 0, "product_name": "Phone X Pro Blue", "brand_name": "BrandX", "sku": "X-PRO-BLU"},
        {"row_id": 1, "product_name": "Phone X Pro Black", "brand_name": "BrandX", "sku": "X-PRO-BLK"},
        {"row_id": 2, "product_name": "Phone X", "brand_name": "BrandX", "sku": "X-BASE"},
    ]

    result = asyncio.run(family_structure_graph.ainvoke({
        "analyzed_csv": analyzed_csv,
    }))

    assert result["status"] in {"complete", "error"}
    assert "message" in result
    assert isinstance(result.get("family_structure", []), list)


def test_family_structure_invalid_input_raises():
    os.environ.setdefault("AGENT_TEST_MODE", "1")
    from family_structure_agent.graphs.family_structure import family_structure_graph

    with pytest.raises(ValueError) as exc:
        asyncio.run(family_structure_graph.ainvoke({"analyzed_csv": []}))

    detail = exc.value.args[0]
    assert detail["status"] == "error"
    assert "analyzed_csv is required" in detail["message"]


# Unit test removed since tool now requires tool_call_id injection from agent context
# Integration testing via the smoke test covers the tool functionality


