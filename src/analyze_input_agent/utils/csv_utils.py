import csv
from typing import List


def detect_delimiter(csv_content: str, sample_size: int = 5) -> str:
    lines = csv_content.splitlines()[:sample_size]
    return ";" if sum(l.count(";") for l in lines) > sum(l.count(",") for l in lines) else ","


def build_clean_headers(header_row: List[str]) -> List[str]:
    clean_headers: List[str] = []
    seen = set()
    for idx, h in enumerate(header_row):
        hdr = (h or f"column_{idx}").strip()
        if hdr in seen:
            count = 1
            while f"{hdr}_{count}" in seen:
                count += 1
            hdr = f"{hdr}_{count}"
        clean_headers.append(hdr)
        seen.add(hdr)
    return clean_headers


