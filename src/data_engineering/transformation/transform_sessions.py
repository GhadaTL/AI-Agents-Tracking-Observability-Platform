
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


PROJECT_ROOT = Path(__file__).resolve().parents[3]

BRONZE_DIR = (
    PROJECT_ROOT / "data" / "bronze" / "public_dataset"
)

SILVER_DIR = (
    PROJECT_ROOT / "data" / "silver" / "public_dataset" / "sessions"
)

QUARANTINE_DIR = (
    PROJECT_ROOT / "data" / "silver" / "quarantine"
)


SESSION_SCHEMA = pa.schema([
    ("session_id", pa.string()),
    ("source_type", pa.string()),
    ("agent_id", pa.string()),
    ("agent_name", pa.string()),
    ("framework", pa.string()),
    ("model", pa.string()),
    ("models", pa.list_(pa.string())),
    ("task_type", pa.string()),
    ("benchmark", pa.string()),
    ("harness", pa.string()),
    ("start_time", pa.timestamp("us", tz="UTC")),
    ("end_time", pa.timestamp("us", tz="UTC")),
    ("status", pa.string()),
    ("total_tokens", pa.int64()),
    ("max_tokens", pa.int64()),
    ("collected_at", pa.timestamp("us", tz="UTC")),
    # Pipeline lineage
    ("source_file", pa.string()),
    ("batch_id", pa.string()),
    ("ingested_at", pa.timestamp("us", tz="UTC")),
])


QUARANTINE_SCHEMA = pa.schema([
    ("session_id", pa.string()),
    ("source_file", pa.string()),
    ("reason", pa.string()),
])


def parse_timestamp(value):
    """Convert an ISO timestamp to UTC."""
    if value is None:
        return None

    try:
        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if timestamp.tzinfo is None:
            return None

        return timestamp.astimezone(timezone.utc)

    except (ValueError, TypeError, AttributeError):
        return None


def transform_sessions():
    if not BRONZE_DIR.exists():
        raise FileNotFoundError(BRONZE_DIR)

    source_files = sorted(BRONZE_DIR.glob("*.parquet"))

    if not source_files:
        raise FileNotFoundError("No Bronze Parquet files found.")

    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)

    sessions = []
    quarantined = []
    seen_session_ids = set()

    for source_file in source_files:
        table = pq.read_table(source_file)

        for row in table.to_pylist():

            session_id = row.get("session_id")
            source_type = row.get("source_type")

            # Validate required fields
            reason = None

            if not session_id:
                reason = "Missing session_id"

            elif source_type != "public_dataset":
                reason = "Invalid source_type"

            elif session_id in seen_session_ids:
                reason = "Duplicate session_id"

            if reason:
                quarantined.append({
                    "session_id": session_id,
                    "source_file": source_file.name,
                    "reason": reason,
                })
                continue

            seen_session_ids.add(session_id)

            models = row.get("models")

            if models is not None:
                models = list(models)

            # Derive a primary model only if unambiguous
            model = (
                models[0]
                if models and len(set(models)) == 1
                else None
            )

            sessions.append({
                "session_id": session_id,
                "source_type": source_type,
                "agent_id": None,
                "agent_name": None,
                "framework": None,
                "model": model,
                "models": models,
                "task_type": None,
                "benchmark": row.get("benchmark"),
                "harness": row.get("harness"),
                "start_time": None,
                "end_time": None,
                "status": None,
                "total_tokens": row.get("total_tokens"),
                "max_tokens": row.get("max_tokens"),
                "collected_at": parse_timestamp(
                    row.get("collected_at")
                ),
                "source_file": row.get("source_file"),
                "batch_id": row.get("batch_id"),
                "ingested_at": parse_timestamp(
                    row.get("ingested_at")
                ),
            })

    # Write Silver sessions
    silver_table = pa.Table.from_pylist(
        sessions,
        schema=SESSION_SCHEMA,
    )

    output_file = SILVER_DIR / "silver_sessions.parquet"

    pq.write_table(
        silver_table,
        output_file,
        compression="snappy",
    )

    # Write quarantine report
    quarantine_file = (
        QUARANTINE_DIR / "quarantined_sessions.parquet"
    )

    if quarantined:
        quarantine_table = pa.Table.from_pylist(
            quarantined,
            schema=QUARANTINE_SCHEMA,
        )

        pq.write_table(
            quarantine_table,
            quarantine_file,
            compression="snappy",
        )
    elif quarantine_file.exists():
        quarantine_file.unlink()

    print("\n========== SESSION TRANSFORMATION ==========")
    print(f"Bronze files processed: {len(source_files)}")
    print(f"Silver sessions: {len(sessions):,}")
    print(f"Quarantined sessions: {len(quarantined):,}")
    print(f"Output: {output_file}")


if __name__ == "__main__":
    transform_sessions()
