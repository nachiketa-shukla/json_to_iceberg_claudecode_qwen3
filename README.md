# JSON to Iceberg Pipeline

A minimal, clean Python pipeline to load JSON from SaaS APIs, register with Iceberg, and write to S3.

## Installation

```bash
pip install polars pyiceberg[rest]
```

## Quick Start

```python
from config import IcebergConfig, S3Config, PipelineConfig
from pipeline import run_pipeline

config = PipelineConfig(
    json_path="data/response.json",
    iceberg=IcebergConfig(
        rest_uri="http://localhost:8181",
        warehouse="s3://my-bucket/warehouse",
    ),
    s3=S3Config(
        endpoint="s3.amazonaws.com",
        bucket="my-bucket",
    ),
    table_name="saas_data",
    namespace="production",
)

s3_path = run_pipeline("data/response.json", config)
print(f"Data written to: {s3_path}")
```

## Features

- **Nested JSON handling**: Flattens deeply nested structures with dot-notation keys
- **Schema inference**: Automatically infers types from sample data
- **Null handling**: Transforms schema to ensure no nullable fields
- **Minimal dependencies**: Only `polars` and `pyiceberg[rest]`
- **S3-compatible**: Works with any S3-compatible storage

## Files

- `config.py`: Configuration types
- `loader.py`: JSON loading and flattening
- `schema.py`: Schema inference and transformation
- `iceberg.py`: Catalog registration
- `writer.py`: S3 writing
- `pipeline.py`: Main pipeline orchestration

## API Response Formats Supported

- Array of objects: `[{...}, {...}]`
- Nested with common keys: `{"data": [...], "metadata": {...}}`
- Mixed nested structures: recursively extracts record-like objects