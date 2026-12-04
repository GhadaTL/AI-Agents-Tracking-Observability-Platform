
import json
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]

SILVER = ROOT / "data/silver/public_dataset"
GOLD = ROOT / "data/gold/public_dataset"


def save(records, folder, filename):
    folder.mkdir(parents=True, exist_ok=True)

    if records:
        table = pa.Table.from_pylist(records)
    else:
        table = pa.table({
            "tool_name": pa.array([], type=pa.string()),
            "tool_call_count": pa.array([], type=pa.int64()),
        })

    output_file = folder / filename

    pq.write_table(
        table,
        output_file,
        compression="snappy",
    )

    print(f"{filename}: {table.num_rows:,} rows")


def main():
    # Load Silver tables
    sessions = pq.read_table(
        SILVER / "sessions/silver_sessions.parquet"
    ).to_pylist()

    spans = pq.read_table(
        SILVER / "spans/silver_spans.parquet"
    ).to_pylist()

    attributes = pq.read_table(
        SILVER / "span_attributes/silver_span_attributes.parquet"
    ).to_pylist()

    # ==================================================
    # GOLD 1: AGENT SESSIONS
    # ==================================================

    span_counts = Counter(
        span["session_id"] for span in spans
    )

    session_gold = []

    for session in sessions:
        session_gold.append({
            "session_id": session["session_id"],
            "source_type": session["source_type"],
            "harness": session["harness"],
            "benchmark": session["benchmark"],
            "total_tokens": session["total_tokens"],
            "max_tokens": session["max_tokens"],
            "span_count": span_counts[session["session_id"]],
        })

    save(
        session_gold,
        GOLD / "agent_sessions",
        "agent_sessions.parquet",
    )

    # ==================================================
    # GOLD 2: AGENT PERFORMANCE
    # ==================================================

    grouped = defaultdict(lambda: {
        "source_type": None,
        "operation_name": None,
        "span_count": 0,
        "total_duration_ms": 0.0,
        "duration_count": 0,
        "error_count": 0,
    })

    for span in spans:
        key = (
            span["source_type"],
            span["name"] or "unknown",
        )

        item = grouped[key]
        item["source_type"] = key[0]
        item["operation_name"] = key[1]
        item["span_count"] += 1

        if span["duration_ms"] is not None:
            item["total_duration_ms"] += span["duration_ms"]
            item["duration_count"] += 1

        # Preserve source status codes; code 2 is counted
        # separately, pending confirmation of dataset semantics.
        if span["status"] == 2:
            item["error_count"] += 1

    performance = []

    for item in grouped.values():
        duration_count = item.pop("duration_count")
        total_duration = item.pop("total_duration_ms")

        item["avg_duration_ms"] = (
            total_duration / duration_count
            if duration_count
            else None
        )

        item["status_code_2_count"] = item.pop("error_count")

        performance.append(item)

    save(
        performance,
        GOLD / "agent_performance",
        "agent_performance.parquet",
    )

    # ==================================================
    # GOLD 3: TOOL USAGE
    # ==================================================

    tool_counter = Counter()

    for row in attributes:
        raw_names = row.get("tool_call_names")

        if not raw_names:
            continue

        try:
            tool_names = json.loads(raw_names)
        except (json.JSONDecodeError, TypeError):
            continue

        if not isinstance(tool_names, list):
            continue

        for name in tool_names:
            if isinstance(name, str) and name:
                tool_counter[name] += 1

    tool_gold = [
        {
            "tool_name": name,
            "tool_call_count": count,
        }
        for name, count in sorted(tool_counter.items())
    ]

    save(
        tool_gold,
        GOLD / "tool_usage",
        "tool_usage.parquet",
    )

    print("\n========== GOLD BUILD COMPLETED ==========")
    print(f"Sessions: {len(session_gold):,}")
    print(f"Performance groups: {len(performance):,}")
    print(f"Distinct tools: {len(tool_gold):,}")


if __name__ == "__main__":
    main()
