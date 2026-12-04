
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pyarrow as pa
import pyarrow.parquet as pq


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[3]

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "public_dataset"
BRONZE_DIR = PROJECT_ROOT / "data" / "bronze" / "public_dataset"

# Ingestion metadata
SOURCE_TYPE = "public_dataset"


def ingest_public_dataset() -> None:
    """Ingest raw Parquet files into the Bronze layer."""

    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Raw directory not found: {RAW_DIR}")

    source_files = sorted(RAW_DIR.glob("*.parquet"))

    if not source_files:
        raise FileNotFoundError(f"No Parquet files found in: {RAW_DIR}")

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    batch_id = str(uuid4())
    ingested_at = datetime.now(timezone.utc).isoformat()

    total_rows = 0

    print(f"Starting Bronze ingestion: {len(source_files)} files")

    for source_file in source_files:
        table = pq.read_table(source_file)

        row_count = table.num_rows

        metadata = {
            "source_type": SOURCE_TYPE,
            "source_file": source_file.name,
            "ingested_at": ingested_at,
            "batch_id": batch_id,
        }

        for column_name, value in metadata.items():
            table = table.append_column(
                column_name,
                pa.array([value] * row_count, type=pa.string()),
            )

        output_file = BRONZE_DIR / source_file.name

        pq.write_table(
            table,
            output_file,
            compression="snappy",
        )

        total_rows += row_count

        print(
            f"Ingested {source_file.name}: "
            f"{row_count:,} rows"
        )

    print("\nBronze ingestion completed.")
    print(f"Files processed: {len(source_files)}")
    print(f"Total rows ingested: {total_rows:,}")
    print(f"Batch ID: {batch_id}")
    print(f"Output directory: {BRONZE_DIR}")


if __name__ == "__main__":
    ingest_public_dataset()
