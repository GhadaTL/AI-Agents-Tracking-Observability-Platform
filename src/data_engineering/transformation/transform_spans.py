
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BRONZE_DIR = PROJECT_ROOT / "data/bronze/public_dataset"
OUTPUT_DIR = PROJECT_ROOT / "data/silver/public_dataset/spans"
QUARANTINE_DIR = PROJECT_ROOT / "data/silver/quarantine"

SCHEMA = pa.schema([
    ("source_type", pa.string()),
    ("trace_id", pa.string()),
    ("span_id", pa.string()),
    ("parent_span_id", pa.string()),
    ("session_id", pa.string()),
    ("name", pa.string()),
    ("kind", pa.string()),
    ("type", pa.string()),
    ("start_time", pa.string()),
    ("end_time", pa.string()),
    ("duration_ms", pa.float64()),
    ("status", pa.int64()),
    ("error_message", pa.string()),
    ("source_file", pa.string()),
    ("batch_id", pa.string()),
])

def transform():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)

    records = []
    quarantined = []
    seen = set()

    for file in sorted(BRONZE_DIR.glob("*.parquet")):
        table = pq.read_table(file)

        for session in table.to_pylist():
            for span in session.get("spans") or []:
                trace_id = span.get("trace_id")
                span_id = span.get("span_id")
                session_id = span.get("session_id")

                key = (
                    session.get("source_type"),
                    trace_id,
                    span_id,
                )

                if not trace_id or not span_id or not session_id:
                    quarantined.append({
                        "session_id": session.get("session_id"),
                        "source_file": file.name,
                        "reason": "Missing required span identifier",
                    })
                    continue

                if key in seen:
                    quarantined.append({
                        "session_id": session_id,
                        "source_file": file.name,
                        "reason": "Duplicate span composite key",
                    })
                    continue

                seen.add(key)

                start = span.get("start_time")
                end = span.get("end_time")
                duration = None

                if start is not None and end is not None:
                    try:
                        duration = (
                            end - start
                        ).total_seconds() * 1000
                        if duration < 0:
                            duration = None
                    except (TypeError, AttributeError):
                        duration = None

                status_obj = span.get("status") or {}
                status_code = status_obj.get("code")

                records.append({
                    "source_type": session.get("source_type"),
                    "trace_id": trace_id,
                    "span_id": span_id,
                    "parent_span_id": span.get("parent_span_id"),
                    "session_id": session_id,
                    "name": span.get("name"),
                    "kind": span.get("kind"),
                    "type": span.get("type"),
                    "start_time": str(start) if start is not None else None,
                    "end_time": str(end) if end is not None else None,
                    "duration_ms": duration,
                    "status": status_code,
                    "error_message": status_obj.get("message"),
                    "source_file": session.get("source_file"),
                    "batch_id": session.get("batch_id"),
                })

    output = pa.Table.from_pylist(records, schema=SCHEMA)
    pq.write_table(
        output,
        OUTPUT_DIR / "silver_spans.parquet",
        compression="snappy",
    )

    if quarantined:
        pq.write_table(
            pa.Table.from_pylist(quarantined),
            QUARANTINE_DIR / "quarantined_spans.parquet",
            compression="snappy",
        )

    print("========== SILVER SPANS ==========")
    print(f"Spans: {len(records):,}")
    print(f"Quarantined: {len(quarantined):,}")
    print(f"Output: {OUTPUT_DIR}")

if __name__ == "__main__":
    transform()
