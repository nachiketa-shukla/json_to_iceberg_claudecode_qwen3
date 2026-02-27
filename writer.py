"""S3 writer for Iceberg tables."""
from pathlib import Path
from typing import Any

try:
    import polars as pl
    from pyiceberg.table import Table
    POLARS_AVAILABLE = True
except ImportError:
    POLARS_AVAILABLE = False


def write_to_s3(
    records: list[dict[str, Any]],
    schema: dict[str, str],
    s3_config: dict[str, Any],
    table: Table | None = None,
    table_identifier: str | None = None,
    partition_by: list[str] | None = None,
    output_format: str = "parquet",
) -> str:
    """
    Write records to S3-compatible storage.

    Args:
        records: Data records to write
        schema: Column type mapping
        s3_config: S3 configuration (endpoint, bucket, etc.)
        table: Optional PyIceberg Table for metadata
        table_identifier: Table identifier for location lookup
        partition_by: Columns to partition by
        output_format: Output format ("parquet" or "avro")

    Returns:
        Path to written data
    """
    if not POLARS_AVAILABLE:
        raise ImportError(
            "polars and pyiceberg are required. "
            "Install with: pip install polars pyiceberg[rest]"
        )

    # Convert schema to Polars types
    type_map = {
        "string": pl.String,
        "int": pl.Int32,
        "long": pl.Int64,
        "float": pl.Float32,
        "double": pl.Float64,
        "boolean": pl.Boolean,
        "date": pl.String,  # Store as ISO string
        "timestamp": pl.String,
        "binary": pl.Binary,
    }

    schema_pl = {
        col: type_map.get(ice_type, pl.String) for col, ice_type in schema.items()
    }

    # Create DataFrame
    df = pl.DataFrame(records).with_columns([
        pl.col(col).cast(dtype, strict=False)
        for col, dtype in schema_pl.items()
        if col in df.columns
    ])

    # Determine output path
    bucket = s3_config.get("bucket", "default-bucket")
    path_prefix = s3_config.get("path_prefix", "data")

    if table and hasattr(table, "location") and table.location:
        s3_path = table.location
    elif table_identifier:
        s3_path = f"s3a://{bucket}/{path_prefix}/{table_identifier}"
    else:
        s3_path = f"s3a://{bucket}/{path_prefix}/table_{hash(tuple(schema.keys())) % 10000:04d}"

    # Add format suffix
    if output_format == "parquet":
        s3_path += ".parquet"
    elif output_format == "avro":
        s3_path += ".avro"

    # Write to S3
    write_options = {
        "storage_options": {
            "endpoint": s3_config.get("endpoint"),
            "region": s3_config.get("region", "us-east-1"),
            "allow_bucket_creation": "true",
            "allow_bucket_deletion": "true",
        }
    }

    if partition_by:
        df.write_parquet(
            s3_path,
            partition_by=partition_by,
            **write_options,
        )
    else:
        df.write_parquet(s3_path, **write_options)

    return s3_path


def write_iceberg_table(
    records: list[dict[str, Any]],
    schema: dict[str, str],
    table: Table,
    batch_size: int = 50000,
) -> None:
    """
    Write records to an existing Iceberg table.

    Args:
        records: Data records to write
        schema: Column type mapping
        table: PyIceberg Table object
        batch_size: Batch size for writing
    """
    if not POLARS_AVAILABLE:
        raise ImportError("polars and pyiceberg are required")

    # Convert to Polars DataFrame
    type_map = {
        "string": pl.String,
        "int": pl.Int32,
        "long": pl.Int64,
        "float": pl.Float32,
        "double": pl.Float64,
        "boolean": pl.Boolean,
    }
    schema_pl = {col: type_map.get(t, pl.String) for col, t in schema.items()}

    # Process in batches
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        df = pl.DataFrame(batch)

        # Cast to schema types
        for col, dtype in schema_pl.items():
            if col in df.columns:
                df = df.with_columns(pl.col(col).cast(dtype, strict=False))

        # Append to table
        table.append(df)