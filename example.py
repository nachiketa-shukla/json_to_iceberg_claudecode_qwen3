"""Example usage of the JSON to Iceberg pipeline."""
import json
from pathlib import Path

from config import IcebergConfig, S3Config, PipelineConfig
from pipeline import JsonToIcebergPipeline


def create_sample_json(path: str) -> None:
    """Create a sample nested JSON file for testing."""
    sample_data = {
        "metadata": {"version": "1.0", "source": "saas-api"},
        "results": [
            {
                "id": 1,
                "name": "Project Alpha",
                "status": "active",
                "metrics": {
                    "clicks": 1500,
                    "conversions": 45,
                    "revenue": 1250.50,
                },
                "tags": ["priority", "q1"],
                "created_at": "2024-01-15T10:30:00Z",
            },
            {
                "id": 2,
                "name": "Project Beta",
                "status": "pending",
                "metrics": {
                    "clicks": 800,
                    "conversions": 20,
                    "revenue": 600.00,
                },
                "tags": ["standard"],
                "created_at": "2024-01-16T14:20:00Z",
            },
        ],
    }
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(sample_data, f, indent=2)


def main():
    # Create sample data
    json_path = "data/sample_response.json"
    create_sample_json(json_path)
    print(f"Created sample JSON at: {json_path}")

    # Configure pipeline
    config = PipelineConfig(
        json_path=json_path,
        iceberg=IcebergConfig(
            rest_uri="http://localhost:8181",  # Change to your REST catalog
            warehouse="s3://your-bucket/warehouse",  # Change to your warehouse
        ),
        s3=S3Config(
            endpoint="s3.amazonaws.com",  # Change for your S3 endpoint
            bucket="your-bucket",  # Change to your bucket
        ),
        table_name="saas_projects",
        namespace="default",
        partition_by=["status"],  # Optional partition column
        properties={
            "write.format.default": "parquet",
            "commit.retry.min-wait-ms": "100",
        },
    )

    # Run pipeline
    print("\nRunning pipeline...")
    pipeline = JsonToIcebergPipeline(config)
    s3_path = pipeline.run()

    print(f"\nSuccess! Data written to: {s3_path}")
    print(f"Schema: {pipeline.schema}")
    print(f"Records processed: {len(pipeline.records)}")


if __name__ == "__main__":
    main()