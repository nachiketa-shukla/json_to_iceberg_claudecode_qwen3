"""JSON loading and flattening utilities for nested SaaS API responses."""
import json
from pathlib import Path
from typing import Any


def load_json_file(path: str | Path) -> list[dict[str, Any]]:
    """Load JSON file, handling various formats (array or object with nested records)."""
    path = Path(path)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Normalize to list of records
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        # Common patterns: {"data": [...]}, {"records": [...]}, {"results": [...]}
        for key in ("data", "records", "results", "items", "objects"):
            if key in data and isinstance(data[key], list):
                return data[key]
        # If dict has mixed content, try to find nested lists
        return _extract_records(data)
    raise ValueError(f"Expected list or dict, got {type(data)}")


def _extract_records(obj: Any) -> list[dict[str, Any]]:
    """Recursively extract all record-like structures from nested objects."""
    if isinstance(obj, list):
        return [item for sublist in obj for item in _extract_records(sublist)]
    if isinstance(obj, dict):
        # Check if this dict looks like a record (no nested lists or few keys)
        list_keys = [k for k, v in obj.items() if isinstance(v, list)]
        if len(list_keys) <= 1:
            return [obj]
        records = []
        for value in obj.values():
            if isinstance(value, list):
                for item in value:
                    records.extend(_extract_records(item))
        return records if records else [obj]
    return []


def flatten_record(record: dict[str, Any], prefix: str = "", max_depth: int = 10) -> dict[str, Any]:
    """
    Flatten a nested record into dot-notation keys.

    Args:
        record: Nested dictionary to flatten
        prefix: Key prefix for nested fields
        max_depth: Maximum nesting depth to flatten

    Returns:
        Flattened dictionary with dot-separated keys
    """
    items: dict[str, Any] = {}

    def _flatten(obj: Any, current_key: str, depth: int) -> None:
        if depth > max_depth:
            items[current_key] = obj
            return

        if isinstance(obj, dict):
            for k, v in obj.items():
                new_key = f"{current_key}.{k}" if current_key else k
                _flatten(v, new_key, depth + 1)
        elif isinstance(obj, list):
            # Convert lists to JSON strings for simplicity
            items[current_key] = json.dumps(obj)
        else:
            items[current_key] = obj

    _flatten(record, prefix, 0)
    return items


def load_and_flatten(path: str | Path) -> tuple[list[dict[str, Any]], list[str]]:
    """
    Load JSON and flatten all records.

    Returns:
        Tuple of (flattened_records, column_names)
    """
    records = load_json_file(path)
    flattened = [flatten_record(r) for r in records]

    # Collect all column names from all records
    columns = sorted({col for r in flattened for col in r.keys()})

    return flattened, columns