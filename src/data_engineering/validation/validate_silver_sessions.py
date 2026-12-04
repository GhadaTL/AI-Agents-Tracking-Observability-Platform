from pathlib import Path

import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[3]
FILE_PATH = (
    PROJECT_ROOT
    / "data"
    / "silver"
    / "public_dataset"
    / "sessions"
    / "silver_sessions.parquet"
)

table = pq.read_table(FILE_PATH)
rows = table.to_pylist()

session_ids = [row["session_id"] for row in rows]

print("========== SILVER SESSIONS VALIDATION ==========")
print(f"Rows: {len(rows)}")
print(f"Columns: {table.column_names}")
print(f"Unique session IDs: {len(set(session_ids))}")
print(f"Missing session IDs: {sum(x is None for x in session_ids)}")
print(
    "Invalid source_type:",
    sum(row["source_type"] != "public_dataset" for row in rows),
)
print(
    "Sessions with models:",
    sum(row["models"] is not None for row in rows),
)
print(
    "Sessions with collected_at:",
    sum(row["collected_at"] is not None for row in rows),
)

print("\n========== SCHEMA ==========")
print(table.schema)

print("\n========== VALIDATION RESULT ==========")
if (
    len(rows) == 1781
    and len(set(session_ids)) == 1781
    and all(session_id is not None for session_id in session_ids)
    and all(row["source_type"] == "public_dataset" for row in rows)
):
    print("VALIDATION PASSED")
else:
    print("VALIDATION FAILED")