import os
import base64
import asyncio
import pytest


def test_analyze_input_simple_complete():
    os.environ["ANALYZE_TEST_MODE"] = "1"
    # Lazy import after setting env var
    from analyze_input_agent.graphs.analyze_input_simple import analyze_input_simple_graph

    # Build a tiny CSV with all critical fields
    csv_text = (
        "product_name,ean,sku,price,brand_name\n"
        "Widget A,1234567890123,SKU-001,9.99,ACME Inc\n"
        "Widget B,2345678901234,SKU-002,19.99,ACME Inc\n"
    )
    content_b64 = base64.b64encode(csv_text.encode("utf-8")).decode("utf-8")

    result = asyncio.run(analyze_input_simple_graph.ainvoke({
        "file_dict": {"file_type": "csv", "content_base64": content_b64},
        "supplier_name": "TestSupplier",
        "number_of_rows": 10,
    }))

    assert result["status"] in {"complete", "missing"}
    assert isinstance(result.get("analyzed_csv"), list)
    assert len(result["analyzed_csv"]) == 2
    for row in result["analyzed_csv"]:
        assert row["items_in_packaging"] == 1
        assert row["color"] is None
        assert row["size"] is None


def test_analyze_input_with_new_fields():
    os.environ["ANALYZE_TEST_MODE"] = "1"
    from analyze_input_agent.graphs.analyze_input_simple import analyze_input_simple_graph

    csv_text = (
        "product_name,color,size,items_in_packaging\n"
        "Widget C,Blue,M,2\n"
    )
    content_b64 = base64.b64encode(csv_text.encode("utf-8")).decode("utf-8")

    result = asyncio.run(analyze_input_simple_graph.ainvoke({
        "file_dict": {"file_type": "csv", "content_base64": content_b64},
        "supplier_name": "TestSupplier",
        "number_of_rows": 10,
    }))

    row = result["analyzed_csv"][0]
    assert row["color"] == "Blue"
    assert row["size"] == "M"
    assert row["items_in_packaging"] == 2


def test_analyze_input_with_complex_size_formatting():
    os.environ["ANALYZE_TEST_MODE"] = "1"
    from analyze_input_agent.graphs.analyze_input_simple import analyze_input_simple_graph

    # Test with complex size information like the example provided
    # In test mode, we need to put the size data in a 'size' column for it to be extracted
    csv_text = (
        "product_name,size\n"
        "Bissell Cleaner,Productbreedte: 30 cm; Productdiepte: 40 cm; Producthoogte: 120 cm; Gewicht: 5.6 kg; Kabellengte: 8 m; Reservoir voor vuil water: 600 ml; Watertank capaciteit: 1.7 l\n"
    )
    content_b64 = base64.b64encode(csv_text.encode("utf-8")).decode("utf-8")

    result = asyncio.run(analyze_input_simple_graph.ainvoke({
        "file_dict": {"file_type": "csv", "content_base64": content_b64},
        "supplier_name": "TestSupplier",
        "number_of_rows": 10,
        "delimiter": ",",  # Explicitly specify comma delimiter
    }))

    row = result["analyzed_csv"][0]
    # The size should be extracted (in test mode, it's passed through directly)
    size = row.get("size")
    assert size is not None
    # In test mode, the raw size data is passed through
    # When not in test mode, the LLM would format it according to our new prompt rules
    assert "30 cm" in size
    assert "5.6 kg" in size


def test_analyze_input_invalid_input_raises():
    os.environ["ANALYZE_TEST_MODE"] = "1"
    from analyze_input_agent.graphs.analyze_input_simple import analyze_input_simple_graph

    with pytest.raises(ValueError) as exc:
        asyncio.run(analyze_input_simple_graph.ainvoke({}))

    detail = exc.value.args[0]
    assert detail["status"] == "error"
    assert "file_path or file_dict must be provided" in detail["message"]


