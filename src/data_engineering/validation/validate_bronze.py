
from collections import Counter
from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BRONZE_DIR = PROJECT_ROOT / "data" / "bronze" / "public_dataset"


def parse_timestamp(value):
    """Parse an ISO 8601 timestamp."""
    if not value:
        return None

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def validate_bronze():
    files = sorted(BRONZE_DIR.glob("*.parquet"))

    if not files:
        raise FileNotFoundError(f"No files found in {BRONZE_DIR}")

    session_ids = set()
    span_keys = set()

    issues = Counter()
    null_fields = Counter()
    status_counts = Counter()

    total_sessions = 0
    total_spans = 0

    for file in files:
        table = pq.read_table(file)

        for session in table.to_pylist():
            total_sessions += 1

            session_id = session.get("session_id")
            source_type = session.get("source_type")

            if not session_id:
                issues["missing_session_id"] += 1
            elif session_id in session_ids:
                issues["duplicate_session_id"] += 1
            else:
                session_ids.add(session_id)

            if source_type != "public_dataset":
                issues["invalid_source_type"] += 1

            for field, value in session.items():
                if value is None:
                    null_fields[f"session.{field}"] += 1

            for span in session.get("spans") or []:
                total_spans += 1

                # Required identifiers
                trace_id = span.get("trace_id")
                span_id = span.get("span_id")

                if not trace_id:
                    issues["missing_trace_id"] += 1

                if not span_id:
                    issues["missing_span_id"] += 1

                key = (source_type, trace_id, span_id)

                if None not in key:
                    if key in span_keys:
                        issues["duplicate_span_key"] += 1
                    else:
                        span_keys.add(key)

                if span.get("session_id") != session_id:
                    issues["session_id_mismatch"] += 1

                # Nested null checks
                for field, value in span.items():
                    if value is None:
                        null_fields[f"span.{field}"] += 1

                for nested_name in (
                    "attributes",
                    "resource_attributes",
                    "status",
                ):
                    nested = span.get(nested_name) or {}

                    for field, value in nested.items():
                        if value is None:
                            null_fields[
                                f"span.{nested_name}.{field}"
                            ] += 1

                # Timestamp validation
                start = parse_timestamp(span.get("start_time"))
                end = parse_timestamp(span.get("end_time"))

                if start is None:
                    issues["invalid_start_time"] += 1

                if end is None:
                    issues["invalid_end_time"] += 1

                if start and end:
                    if end < start:
                        issues["negative_duration"] += 1

                # Token validation
                attributes = span.get("attributes") or {}

                for token_field in (
                    "gen_ai.usage.input_tokens",
                    "gen_ai.usage.output_tokens",
                ):
                    value = attributes.get(token_field)

                    if value is not None and value < 0:
                        issues["negative_tokens"] += 1

                # Preserve original status codes
                status = span.get("status") or {}
                status_counts[status.get("code")] += 1

    print("\n========== BRONZE QUALITY AUDIT ==========")
    print(f"Files: {len(files)}")
    print(f"Sessions: {total_sessions:,}")
    print(f"Spans: {total_spans:,}")

    print("\n========== NESTED NULL COUNTS ==========")
    if null_fields:
        for field, count in null_fields.most_common():
            print(f"{field}: {count:,}")
    else:
        print("No null values detected.")

    print("\n========== QUALITY ISSUES ==========")
    if issues:
        for issue, count in issues.most_common():
            print(f"{issue}: {count:,}")
    else:
        print("No quality issues detected.")

    print("\n========== SOURCE STATUS CODES ==========")
    for code, count in status_counts.items():
        print(f"Code {code}: {count:,}")

    print("\nBronze quality audit completed.")


if __name__ == "__main__":
    validate_bronze()
