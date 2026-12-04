
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "data/silver/public_dataset"

FILES = {
    "sessions": BASE / "sessions/silver_sessions.parquet",
    "spans": BASE / "spans/silver_spans.parquet",
    "attributes": BASE / "span_attributes/silver_span_attributes.parquet",
}

def main():
    tables = {}

    for name, path in FILES.items():
        if not path.exists():
            raise FileNotFoundError(path)

        table = pq.read_table(path)
        tables[name] = table

        print(f"\n{name.upper()}")
        print(f"Rows: {table.num_rows:,}")
        print(f"Columns: {table.column_names}")

    sessions = tables["sessions"].to_pylist()
    spans = tables["spans"].to_pylist()
    attributes = tables["attributes"].to_pylist()

    session_ids = {r["session_id"] for r in sessions}
    span_keys = {
        (r["source_type"], r["trace_id"], r["span_id"])
        for r in spans
    }
    attribute_keys = {
        (r["source_type"], r["trace_id"], r["span_id"])
        for r in attributes
    }

    orphan_spans = sum(
        row["session_id"] not in session_ids for row in spans
    )

    print("\n========== RELATIONSHIP CHECKS ==========")
    print(f"Unique span keys: {len(span_keys):,}")
    print(f"Duplicate span keys: {len(spans) - len(span_keys):,}")
    print(f"Orphan spans: {orphan_spans:,}")
    print(f"Missing attribute records: {len(span_keys - attribute_keys):,}")
    print(f"Extra attribute records: {len(attribute_keys - span_keys):,}")

    passed = (
        len(span_keys) == len(spans)
        and orphan_spans == 0
        and span_keys == attribute_keys
    )

    print("\nVALIDATION PASSED" if passed else "\nVALIDATION FAILED")

if __name__ == "__main__":
    main()
