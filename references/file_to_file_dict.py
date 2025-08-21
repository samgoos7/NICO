#!/usr/bin/env python3
"""
Utility: Convert a local file into the file_dict expected by analyze_input_simple.py

file_dict schema:
{
  "file_type": "csv" | "xlsx",
  "content_base64": "..."
}

Usage:
  python reference/file_to_file_dict.py /path/to/input.csv            # prints JSON to stdout
  python reference/file_to_file_dict.py /path/to/input.xlsx -o out.json

Exit codes:
  0 on success
  1 on error
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from typing import Dict, Any


def build_file_dict(file_path: str) -> Dict[str, Any]:
    if not file_path:
        raise ValueError("file_path is required")
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower().lstrip(".")
    if ext in {"xlsx", "xls"}:
        file_type = "xlsx"
    elif ext == "csv":
        file_type = "csv"
    else:
        raise ValueError(f"Unsupported file type '.{ext}'. Only CSV and Excel (xlsx) are supported")

    with open(file_path, "rb") as fh:
        content_base64 = base64.b64encode(fh.read()).decode("utf-8")

    return {"file_type": file_type, "content_base64": content_base64}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert a file to analyze_input file_dict JSON")
    parser.add_argument("file", help="Path to input CSV/XLSX file")
    parser.add_argument("-o", "--output", help="Write JSON to this path instead of stdout")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON (indent=2)")
    args = parser.parse_args(argv)

    try:
        result = build_file_dict(args.file)
        text = json.dumps(result, indent=2 if args.pretty or args.output else None)
        if args.output:
            out_dir = os.path.dirname(args.output)
            if out_dir and not os.path.exists(out_dir):
                os.makedirs(out_dir)
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(text)
        else:
            print(text)
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


