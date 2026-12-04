
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]

SILVER = ROOT / "data/silver/public_dataset"
OUTPUT = ROOT / "data/gold/public_dataset/session_features"

SESSION_FILE = SILVER / "sessions/silver_sessions.parquet"
SPAN_FILE = SILVER / "spans/silver_spans.parquet"
ATTRIBUTE_FILE = SILVER / "span_attributes/silver_span_attributes.parquet"


def parse_timestamp(value):
    if not value:
        return None

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError, AttributeError):
        return None


def calculate_duration(span):
    start = parse_timestamp(span["start_time"])
    end = parse_timestamp(span["end_time"])

    if start is None or end is None:
        return None

    duration = (end - start).total_seconds() * 1000

    if duration < 0:
        return None

    return duration


def percentile(values, percentile_value):
    if not values:
        return None

    ordered = sorted(values)

    if len(ordered) == 1:
        return ordered[0]

    position = (len(ordered) - 1) * percentile_value
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower

    return (
        ordered[lower] * (1 - weight)
        + ordered[upper] * weight
    )


def main():
    print("Loading Silver datasets...")

    sessions = pq.read_table(SESSION_FILE).to_pylist()
    spans = pq.read_table(SPAN_FILE).to_pylist()
    attributes = pq.read_table(ATTRIBUTE_FILE).to_pylist()

    # 1. Initialize one aggregation record per session
    aggregates = defaultdict(lambda: {
        "span_count": 0,
        "durations": [],
        "status_code_2_count": 0,
        "total_input_tokens": 0,
        "total_output_tokens": 0,
        "tool_call_count": 0,
        "tools": set(),
        "attribute_record_count": 0,
    })

    # 2. Aggregate span-level features
    for span in spans:
        session_id = span["session_id"]
        item = aggregates[session_id]

        item["span_count"] += 1

        duration = calculate_duration(span)

        if duration is not None:
            item["durations"].append(duration)

        if span["status"] == 2:
            item["status_code_2_count"] += 1

    # 3. Aggregate token and tool features
    for row in attributes:
        session_id = row["session_id"]
        item = aggregates[session_id]

        item["attribute_record_count"] += 1
        item["total_input_tokens"] += row["input_tokens"] or 0
        item["total_output_tokens"] += row["output_tokens"] or 0

        raw_names = row["tool_call_names"]

        if not raw_names:
            continue

        try:
            names = json.loads(raw_names)
        except (json.JSONDecodeError, TypeError):
            continue

        if not isinstance(names, list):
            continue

        for name in names:
            if isinstance(name, str) and name:
                item["tool_call_count"] += 1
                item["tools"].add(name)

    # 4. Build one feature record per session
    feature_records = []

    for session in sessions:
        session_id = session["session_id"]
        item = aggregates[session_id]

        durations = item["durations"]
        duration_count = len(durations)

        models = session["models"] or []

        if not models and session["model"]:
            models = [session["model"]]

        feature_records.append({
            "session_id": session_id,
            "source_type": session["source_type"],
            "harness": session["harness"],
            "benchmark": session["benchmark"],
            "span_count": item["span_count"],
            "duration_count": duration_count,
            "avg_duration_ms": (
                sum(durations) / duration_count
                if duration_count else None
            ),
            "max_duration_ms": max(durations) if durations else None,
            "total_duration_ms": sum(durations) if durations else None,
            "p95_duration_ms": percentile(durations, 0.95),
            "total_input_tokens": item["total_input_tokens"],
            "total_output_tokens": item["total_output_tokens"],
            "total_tokens": session["total_tokens"],
            "tool_call_count": item["tool_call_count"],
            "unique_tools_count": len(item["tools"]),
            "status_code_2_count": item["status_code_2_count"],
            "unique_models_count": len(set(models)),
            "attribute_record_count": item["attribute_record_count"],
        })

    # 5. Write output
    OUTPUT.mkdir(parents=True, exist_ok=True)

    output_file = OUTPUT / "session_features.parquet"

    table = pa.Table.from_pylist(feature_records)

    pq.write_table(
        table,
        output_file,
        compression="snappy",
    )

    print("\n========== SESSION FEATURES BUILT ==========")
    print(f"Sessions: {table.num_rows:,}")
    print(f"Features: {len(table.column_names) - 1}")
    print(f"Output: {output_file}")


if __name__ == "__main__":
    main()
