from __future__ import annotations

from typing import List, Dict, Any


def _looks_numeric(value: str) -> bool:
    v = (value or "").strip()
    if not v:
        return False
    # Allow decimals and separators
    digits = [c for c in v if c.isdigit()]
    return len(digits) >= max(1, int(len(v) * 0.5))


def _cell_header_score(value: str) -> int:
    v = (value or "").strip()
    if not v:
        return 0
    # Penalize very long cells (likely descriptions)
    if len(v) > 64:
        return 0
    # Penalize mostly numeric cells
    if _looks_numeric(v):
        return 0
    # Reward typical header-ish strings
    return 1


def detect_csv_rows(rows: List[List[str]]) -> Dict[str, Any]:
    """Heuristically detect header (keys_row) and first data row (starting_row).

    Returns a dict matching the legacy tool shape:
      {"success": bool, "result": {"keys_row": int, "starting_row": int} | None, "error": str | None}
    """
    try:
        if not rows:
            return {"success": False, "result": None, "error": "Missing rows parameter"}

        # Default assumption
        keys_row = 0
        starting_row = 1 if len(rows) > 1 else 0

        # Evaluate up to first 5 rows for better header candidate
        window = rows[: min(len(rows), 5)]
        best_idx = 0
        best_score = -1
        for idx, r in enumerate(window):
            # Header score: count of cells that look header-like
            score = 0
            seen = set()
            for cell in r:
                score += _cell_header_score(str(cell))
                seen.add((str(cell) or "").strip().lower())
            # Prefer uniqueness
            unique_bonus = len([s for s in seen if s])
            score += min(unique_bonus, 10)
            if score > best_score:
                best_score = score
                best_idx = idx

        keys_row = best_idx
        starting_row = min(keys_row + 1, len(rows) - 1)
        if starting_row < 0:
            starting_row = 0

        return {"success": True, "result": {"keys_row": keys_row, "starting_row": starting_row}, "error": None}
    except Exception as exc:
        return {"success": False, "result": None, "error": f"Error detecting CSV rows: {exc}"}


