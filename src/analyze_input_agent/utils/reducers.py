from typing import Any


def analyzed_rows_reducer(existing_value: Any, new_value: Any):
    existing_list = existing_value if isinstance(existing_value, list) else ([existing_value] if existing_value is not None else [])
    new_list = new_value if isinstance(new_value, list) else ([new_value] if new_value is not None else [])

    combined = {item.get("row_id", idx): item for idx, item in enumerate(existing_list)}
    next_index = len(combined)
    for item in new_list:
        key = item.get("row_id")
        if key is None:
            key = next_index
            next_index += 1
        combined[key] = item
    try:
        ordered_keys = sorted(combined.keys())
    except Exception:
        ordered_keys = list(combined.keys())
    return [combined[k] for k in ordered_keys]


def dict_last_reducer(existing_value: Any, new_value: Any):
    return new_value if new_value is not None else existing_value


