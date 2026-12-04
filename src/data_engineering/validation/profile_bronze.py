
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BRONZE_DIR = PROJECT_ROOT / "data" / "bronze" / "public_dataset"

session_count = 0
span_count = 0

session_nulls = Counter()
span_nulls = Counter()
status_counts = Counter()

input_tokens = []
output_tokens = []

files = sorted(BRONZE_DIR.glob("*.parquet"))

if not files:
    raise FileNotFoundError(f"No Parquet files found in {BRONZE_DIR}")

print(f"Profiling {len(files)} Bronze files...")

for file in files:
    table = pq.read_table(file)
    sessions = table.to_pylist()

    for session in sessions:
        session_count += 1

        # Session-level null values
        for field, value in session.items():
            if value is None:
                session_nulls[field] += 1

        # Span-level analysis
        for span in session.get("spans") or []:
            span_count += 1

            for field, value in span.items():
                if value is None:
                    span_nulls[field] += 1

            status = span.get("status") or {}
            status_counts[status.get("code")] += 1

            attributes = span.get("attributes") or {}

            in_tokens = attributes.get("gen_ai.usage.input_tokens")
            out_tokens = attributes.get("gen_ai.usage.output_tokens")

            if in_tokens is not None:
                input_tokens.append(in_tokens)

            if out_tokens is not None:
                output_tokens.append(out_tokens)


print("\n========== BRONZE PROFILE ==========")
print(f"Files: {len(files)}")
print(f"Sessions: {session_count:,}")
print(f"Spans: {span_count:,}")

print("\n========== SESSION NULL COUNTS ==========")
for field, count in session_nulls.most_common():
    print(f"{field}: {count:,} ({count / session_count:.2%})")

print("\n========== SPAN NULL COUNTS ==========")
for field, count in span_nulls.most_common():
    print(f"{field}: {count:,} ({count / span_count:.2%})")

print("\n========== STATUS DISTRIBUTION ==========")
for status, count in status_counts.items():
    print(f"Status {status}: {count:,} ({count / span_count:.2%})")

print("\n========== TOKEN PROFILE ==========")
print(f"Input token values available: {len(input_tokens):,}")
print(f"Output token values available: {len(output_tokens):,}")

if input_tokens:
    print(f"Input tokens min/max: {min(input_tokens)} / {max(input_tokens)}")

if output_tokens:
    print(f"Output tokens min/max: {min(output_tokens)} / {max(output_tokens)}")

print("\nBronze profiling completed.")
