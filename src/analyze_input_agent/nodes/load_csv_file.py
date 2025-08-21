import base64
import io
import csv
from typing import List, Dict, Any

import pandas as pd

from analyze_input_agent.utils.csv_row_detector import detect_csv_rows
from analyze_input_agent.schemas.models import OverallState
from analyze_input_agent.utils.csv_utils import detect_delimiter, build_clean_headers
from analyze_input_agent.utils.config import is_test_mode


def load_csv_file(state: OverallState) -> OverallState:  # type: ignore[override]
    file_dict = state.get("file_dict")
    file_path = state.get("file_path")
    supplier_name = state["supplier_name"]

    if file_path and not file_dict:
        import os
        ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        file_type = 'xlsx' if ext in {'xlsx', 'xls'} else 'csv'
        with open(file_path, 'rb') as fh:
            file_dict = {"file_type": file_type, "content_base64": base64.b64encode(fh.read()).decode('utf-8')}

    file_type = file_dict.get("file_type")
    content_base64 = file_dict.get("content_base64")

    try:
        binary_data = base64.b64decode(content_base64)
    except Exception as err:
        raise ValueError(f"Failed to decode base64 content: {err}")

    if file_type == "xlsx":
        df = pd.read_excel(io.BytesIO(binary_data))
        csv_content = df.to_csv(index=False)
    else:
        csv_content = binary_data.decode("utf-8")

    delimiter = state.get("delimiter") or detect_delimiter(csv_content)

    csv_rows: List[List[str]] = list(
        csv.reader(io.StringIO(csv_content), delimiter=delimiter, quotechar='"')
    )
    if not csv_rows:
        raise ValueError("CSV appears to be empty.")

    if is_test_mode():
        keys_row = 0
        starting_row = 1 if len(csv_rows) > 1 else 0
    else:
        detection = detect_csv_rows(csv_rows[: min(len(csv_rows), 5)])
        if not detection.get("success"):
            raise ValueError(f"Header detection failed: {detection.get('error')}")
        keys_row = detection["result"]["keys_row"]
        starting_row = detection["result"]["starting_row"]

    header_raw = csv_rows[keys_row]
    data_rows = csv_rows[starting_row:]

    n = state.get("number_of_rows")
    if n is not None:
        data_rows = data_rows[:n]

    clean_headers = build_clean_headers(header_raw)

    processed_rows: List[Dict[str, Any]] = []
    for idx, r in enumerate(data_rows):
        row_dict = {clean_headers[i]: (r[i] if i < len(r) else "") for i in range(len(clean_headers))}
        row_dict["supplier"] = supplier_name
        row_dict["row_id"] = idx
        processed_rows.append(row_dict)

    return {
        "supplier_name": state["supplier_name"],
        "number_of_rows": state.get("number_of_rows"),
        "delimiter": state.get("delimiter"),
        "brand_catalogue": state.get("brand_catalogue"),
        "processed_rows": processed_rows,
    }


