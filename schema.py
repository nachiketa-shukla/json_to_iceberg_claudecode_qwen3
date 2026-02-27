"""Schema inference and transformation for Iceberg compatibility."""
from typing import Any
from polars import Schema, DataType


# Polars to Iceberg type mapping
POLARS_TO_ICEBERG = {
    "String": "string",
    "Binary": "binary",
    "Boolean": "boolean",
    "Int8": "int",
    "Int16": "int",
    "Int32": "int",
    "Int64": "long",
    "UInt8": "int",
    "UInt16": "int",
    "UInt32": "int",
    "UInt64": "long",
    "Float32": "float",
    "Float64": "double",
    "Date": "date",
    "Datetime": "timestamp",
    "Time": "time",
}


def infer_schema(records: list[dict[str, Any]]) -> dict[str, str]:
    """
    Infer column types from sample records.

    Returns:
        Dictionary mapping column names to Iceberg type strings
    """
    if not records:
        return {}

    # Sample first 100 records for type inference
    sample = records[: min(100, len(records))]

    schema = {}
    for col in _get_all_columns(records):
        types = set()
        for record in sample:
            val = record.get(col)
            if val is None:
                types.add("null")
            elif isinstance(val, bool):
                types.add("boolean")
            elif isinstance(val, int):
                types.add("long" if abs(val) > 2_147_483_647 else "int")
            elif isinstance(val, float):
                types.add("double")
            elif isinstance(val, str):
                types.add("string")
            elif isinstance(val, bytes):
                types.add("binary")
            elif isinstance(val, (list, dict)):
                types.add("string")  # Store complex types as JSON
        schema[col] = _resolve_type(types)

    return schema


def _get_all_columns(records: list[dict[str, Any]]) -> list[str]:
    """Get all unique column names from records."""
    cols = set()
    for r in records:
        cols.update(r.keys())
    return sorted(cols)


def _resolve_type(types: set[str]) -> str:
    """Resolve a set of inferred types to a single Iceberg type."""
    if "string" in types:
        return "string"
    if "double" in types:
        return "double"
    if "long" in types:
        return "long"
    if "int" in types:
        return "int"
    if "boolean" in types:
        return "boolean"
    if "binary" in types:
        return "binary"
    if "null" in types:
        return "string"  # Default to string for nullable fields
    return "string"


def ensure_no_nulls(schema: dict[str, str]) -> dict[str, str]:
    """
    Transform schema to ensure no nullable fields.

    For Iceberg compatibility, convert nullable types to non-nullable defaults.
    """
    # Iceberg types that can have nulls
    nullable_map = {
        "string": "string",
        "int": "int",
        "long": "long",
        "float": "float",
        "double": "double",
        "boolean": "boolean",
        "date": "date",
        "timestamp": "timestamp",
    }

    return {col: nullable_map.get(t, "string") for col, t in schema.items()}


def infer_polars_schema(records: list[dict[str, Any]]) -> Schema:
    """
    Infer Polars Schema from records for DataFrame creation.

    Returns:
        Polars Schema with optimal types
    """
    if not records:
        from polars import Schema
        return Schema([])

    schema_dict = infer_schema(records)

    # Map to Polars types
    polars_types = {
        "string": str,
        "int": int,
        "long": int,
        "float": float,
        "double": float,
        "boolean": bool,
        "date": str,  # Parse as string, convert later if needed
        "timestamp": str,
        "binary": bytes,
    }

    return Schema({col: polars_types.get(t, str) for col, t in schema_dict.items()})