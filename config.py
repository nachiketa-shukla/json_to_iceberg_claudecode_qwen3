"""Configuration and types for JSON to Iceberg pipeline."""
from typing import Any, Optional
from dataclasses import dataclass


@dataclass
class IcebergConfig:
    """Iceberg catalog configuration."""
    rest_uri: str
    warehouse: str
    catalog_name: str = "default"
    token: Optional[str] = None
    client_id: Optional[str] = None
    client_secret: Optional[str] = None


@dataclass
class S3Config:
    """S3-compatible storage configuration."""
    endpoint: str
    region: str = "us-east-1"
    bucket: str = ""
    path_style: bool = True


@dataclass
class PipelineConfig:
    """Complete pipeline configuration."""
    json_path: str
    iceberg: IcebergConfig
    s3: S3Config
    table_name: str
    namespace: str = "default"
    partition_by: list[str] | None = None
    properties: dict[str, str] | None = None