"""Iceberg catalog registration and management."""
from typing import Any

try:
    from pyiceberg.catalog import load_catalog
    from pyiceberg.schema import Schema
    from pyiceberg.types import (
        NestedField,
        FieldType,
        PrimitiveType,
        StructType,
    )
    PYICEBERG_AVAILABLE = True
except ImportError:
    PYICEBERG_AVAILABLE = False


def create_iceberg_schema(field_types: dict[str, str]) -> dict:
    """
    Create an Iceberg schema definition from field type mapping.

    Returns:
        PyIceberg Schema object or dict schema if pyiceberg not available
    """
    if not PYICEBERG_AVAILABLE:
        return _dict_schema(field_types)

    fields = []
    for col, ice_type in field_types.items():
        field_type = _iceberg_type(ice_type)
        fields.append(NestedField(field_id=len(fields) + 1, name=col, field_type=field_type, required=True))

    return Schema(*fields)


def _iceberg_type(ice_type: str) -> PrimitiveType:
    """Convert Iceberg type string to PyIceberg type."""
    type_map = {
        "string": PrimitiveType(PrimitiveType.Type.STRING),
        "int": PrimitiveType(PrimitiveType.Type.INT),
        "long": PrimitiveType(PrimitiveType.Type.LONG),
        "float": PrimitiveType(PrimitiveType.Type.FLOAT),
        "double": PrimitiveType(PrimitiveType.Type.DOUBLE),
        "boolean": PrimitiveType(PrimitiveType.Type.BOOLEAN),
        "date": PrimitiveType(PrimitiveType.Type.DATE),
        "timestamp": PrimitiveType(PrimitiveType.Type.TIMESTAMP),
        "binary": PrimitiveType(PrimitiveType.Type.BINARY),
    }
    return type_map.get(ice_type, PrimitiveType(PrimitiveType.Type.STRING))


def _dict_schema(field_types: dict[str, str]) -> dict:
    """Create a dict-based schema representation."""
    return {
        "type": "struct",
        "fields": [
            {"id": i + 1, "name": col, "type": ice_type, "required": True}
            for i, (col, ice_type) in enumerate(field_types.items())
        ],
    }


def register_table(
    catalog_config: dict[str, Any],
    namespace: str,
    table_name: str,
    schema: dict,
    location: str | None = None,
    properties: dict[str, str] | None = None,
) -> dict:
    """
    Register a table with the Iceberg REST catalog.

    Args:
        catalog_config: Catalog configuration (rest_uri, warehouse, etc.)
        namespace: Namespace/Database name
        table_name: Table name
        schema: Iceberg schema definition
        location: S3 location for the table
        properties: Additional table properties

    Returns:
        Table identifier dict
    """
    if not PYICEBERG_AVAILABLE:
        raise ImportError(
            "pyiceberg is required for catalog registration. "
            "Install with: pip install pyiceberg[rest]"
        )

    # Extract catalog config
    rest_uri = catalog_config.get("rest_uri")
    warehouse = catalog_config.get("warehouse")
    token = catalog_config.get("token")
    client_id = catalog_config.get("client_id")
    client_secret = catalog_config.get("client_secret")

    # Build catalog properties
    props = {
        "type": "rest",
        "uri": rest_uri,
        "warehouse": warehouse,
    }
    if token:
        props["token"] = token
    if client_id and client_secret:
        props["client_id"] = client_id
        props["client_secret"] = client_secret

    # Load catalog
    catalog = load_catalog(name="default", **props)

    # Create namespace if not exists
    try:
        catalog.create_namespace(namespace)
    except Exception:
        pass  # Namespace may already exist

    # Prepare table properties
    tbl_properties = properties or {}
    if location:
        tbl_properties["location"] = location

    # Create table
    table = catalog.create_table(
        identifier=f"{namespace}.{table_name}",
        schema=schema,
        properties=tbl_properties,
    )

    return {
        "namespace": namespace,
        "name": table_name,
        "identifier": table.identifier,
        "location": table.location,
    }