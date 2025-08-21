import os
import base64
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)


def dict_to_file(file_data: Dict[str, Any], output_path: str, overwrite: bool = False) -> Dict[str, Any]:
    """Write a base64-encoded file payload from a dictionary to disk.

    Args:
        file_data: Dict containing at least key "encoded_data" (base64 string)
        output_path: Destination file path
        overwrite: Whether to overwrite if file exists

    Returns:
        Dict with keys: success (bool), file_path (str|None), file_name (str|None), size_bytes (int|None), error (str|None)
    """
    try:
        if not file_data:
            return {"success": False, "file_path": None, "error": "Missing file_data parameter"}
        if not output_path:
            return {"success": False, "file_path": None, "error": "Missing output_path parameter"}

        if "encoded_data" not in file_data:
            return {"success": False, "file_path": None, "error": "Missing encoded_data in file_data dictionary"}

        if os.path.exists(output_path) and not overwrite:
            return {"success": False, "file_path": None, "error": f"File already exists at {output_path} and overwrite is False"}

        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)

        encoded_data = str(file_data["encoded_data"]) or ""

        # Basic validation for base64 characters before attempting to decode
        if not re.fullmatch(r"[A-Za-z0-9+/]*={0,2}", encoded_data):
            return {"success": False, "file_path": None, "error": "String contains invalid base64 characters"}

        # Add padding if needed
        padding = len(encoded_data) % 4
        if padding:
            encoded_data += "=" * (4 - padding)

        try:
            binary_data = base64.b64decode(encoded_data)
        except Exception as exc:
            return {"success": False, "file_path": None, "error": f"Error decoding base64 data: {exc}"}

        with open(output_path, "wb") as f:
            f.write(binary_data)

        file_size = os.path.getsize(output_path)
        file_name = os.path.basename(output_path)
        logger.info("Wrote file %s to %s (%d bytes)", file_name, output_path, file_size)
        return {"success": True, "file_path": output_path, "file_name": file_name, "size_bytes": file_size, "error": None}

    except Exception as exc:
        logger.exception("Error converting dictionary to file: %s", exc)
        return {"success": False, "file_path": None, "error": f"Error converting dictionary to file: {exc}"}


