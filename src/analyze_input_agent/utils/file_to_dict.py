from __future__ import annotations

import base64
import os
from typing import Dict, Any


def file_to_dict(file_path: str) -> Dict[str, Any]:
    """Convert a local CSV/XLSX file to a file_dict expected by the analyze input graph.

    Returns a dict shaped like the legacy tool response:
      {"success": bool, "result": {"file_type": str, "content_base64": str} | None, "error": str | None}
    """
    try:
        if not file_path:
            return {"success": False, "result": None, "error": "file_path is required"}
        if not os.path.exists(file_path):
            return {"success": False, "result": None, "error": f"File not found: {file_path}"}

        ext = os.path.splitext(file_path)[1].lower().lstrip(".")
        if ext in {"xlsx", "xls"}:
            file_type = "xlsx"
        elif ext == "csv":
            file_type = "csv"
        else:
            return {"success": False, "result": None, "error": f"Unsupported file type '.{ext}'. Only CSV and Excel (xlsx) are supported"}

        with open(file_path, "rb") as fh:
            content_b64 = base64.b64encode(fh.read()).decode("utf-8")

        return {"success": True, "result": {"file_type": file_type, "content_base64": content_b64}, "error": None}
    except Exception as exc:
        return {"success": False, "result": None, "error": str(exc)}


