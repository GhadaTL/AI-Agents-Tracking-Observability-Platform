
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]

FILE = (
    ROOT
    / "data/gold/public_dataset/session_features/session_features.parquet"
)


def main():
    table = pq.read_table(FILE)
    rows = table.to_pylist()

    session_ids = [row["session_id"] for row in rows]

    print("========== SESSION FEATURES VALIDATION ==========")
    print(f"Rows: {table.num_rows:,}")
    print(f"Columns: {table.column_names}")

    assert table.num_rows == 1781, "Unexpected session count"
    assert len(session_ids) == len(set(session_ids)), "Duplicate sessions"

    assert all(row["span_count"] >= 0 for row in rows)
    assert all(row["tool_call_count"] >= 0 for row in rows)
    assert all(row["total_input_tokens"] >= 0 for row in rows)
    assert all(row["total_output_tokens"] >= 0 for row in rows)

    assert all(
        row["duration_count"] == row["span_count"]
        for row in rows
    ), "Some spans have no valid duration"

    assert all(
        row["total_input_tokens"] + row["total_output_tokens"]
        == row["total_tokens"]
        for row in rows
    ), "Token totals do not match"

    print("\nSESSION FEATURES VALIDATION PASSED")


if __name__ == "__main__":
    main()
