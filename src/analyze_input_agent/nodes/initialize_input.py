from typing import List, Dict, Any
import os
import base64
from analyze_input_agent.schemas.models import InputState, OverallState
from analyze_input_agent.utils.file_to_dict import file_to_dict  # local reader util


def initialize_input(state: InputState) -> OverallState:  # type: ignore[override]
    error_parts: List[str] = []

    if not state.get("file_path") and not state.get("file_dict"):
        error_parts.append("file_path or file_dict must be provided")
    if not state.get("supplier_name"):
        error_parts.append("supplier_name is required")

    file_dict = state.get("file_dict")
    file_path = state.get("file_path")

    if file_dict:
        file_type = file_dict.get("file_type")
        if not file_type:
            error_parts.append("file_dict missing file_type")
        elif file_type not in {"csv", "xlsx"}:
            error_parts.append(f"Unsupported file type '{file_type}'. Only CSV and Excel (xlsx) files are supported")

        content_base64 = file_dict.get("content_base64")
        if not content_base64:
            error_parts.append("file_dict missing content_base64")

    elif file_path:
        try:
            result = file_to_dict(file_path)
            if not result.get("success"):
                error_parts.append(f"Failed to read file: {result.get('error', 'Unknown error')}")
            else:
                state["file_dict"] = result["result"]
        except Exception as e:
            error_parts.append(f"Error processing file: {str(e)}")

    overall: OverallState = {**state}  # type: ignore[arg-type]
    overall["brand_catalogue"] = overall.get("brand_catalogue") or []
    overall["analyzed_csv"] = []
    # csv_overview removed from output; keep internal usage only if present upstream

    if error_parts:
        message = "; ".join(error_parts)
        raise ValueError({"status": "error", "message": message})

    return overall


