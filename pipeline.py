"""Main pipeline for JSON to Iceberg S3 write."""
from pathlib import Path
from typing import Any

from config import IcebergConfig, S3Config, PipelineConfig
from loader import load_and_flatten
from schema import infer_schema, ensure_no_nulls, infer_polars_schema
from iceberg import create_iceberg_schema, register_table
from writer import write_to_s3


class JsonToIcebergPipeline:
    """Pipeline to load JSON, infer schema, register with Iceberg, and write to S3."""

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.records: list[dict[str, Any]] = []
        self.schema: dict[str, str] = {}
        self.table = None

    def load(self, path: str | Path | None = None) -> "JsonToIcebergPipeline":
        """Load JSON file and flatten records."""
        load_path = path or self.config.json_path
        self.records, _ = load_and_flatten(load_path)
        return self

    def infer(self) -> "JsonToIcebergPipeline":
        """Infer schema from loaded records."""
        self.schema = infer_schema(self.records)
        return self

    def transform(self) -> "JsonToIcebergPipeline":
        """Transform schema to ensure no nulls."""
        self.schema = ensure_no_nulls(self.schema)
        return self

    def register(self) -> "JsonToIcebergPipeline":
        """Register table with Iceberg catalog."""
        if not self.schema:
            raise ValueError("Schema not inferred. Call infer() first.")

        catalog_config = {
            "rest_uri": self.config.iceberg.rest_uri,
            "warehouse": self.config.iceberg.warehouse,
            "token": self.config.iceberg.token,
            "client_id": self.config.iceberg.client_id,
            "client_secret": self.config.iceberg.client_secret,
        }

        s3_location = f"{self.config.iceberg.warehouse}/{self.config.namespace}/{self.config.table_name}"

        self.table = register_table(
            catalog_config=catalog_config,
            namespace=self.config.namespace,
            table_name=self.config.table_name,
            schema=create_iceberg_schema(self.schema),
            location=s3_location,
            properties=self.config.properties,
        )
        return self

    def write(self) -> str:
        """Write data to S3."""
        if not self.records:
            raise ValueError("No records to write. Call load() first.")

        s3_config = {
            "endpoint": self.config.s3.endpoint,
            "region": self.config.s3.region,
            "bucket": self.config.s3.bucket,
        }

        return write_to_s3(
            records=self.records,
            schema=self.schema,
            s3_config=s3_config,
            table=self.table,
            partition_by=self.config.partition_by,
        )

    def run(self) -> str:
        """Execute full pipeline and return S3 path."""
        return (
            self.load()
            .infer()
            .transform()
            .register()
            .write()
        )


def run_pipeline(json_path: str, config: PipelineConfig) -> str:
    """
    Convenience function to run the full pipeline.

    Args:
        json_path: Path to JSON file
        config: Pipeline configuration

    Returns:
        S3 path where data was written
    """
    return JsonToIcebergPipeline(config).run()