
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]

BRONZE_DIR = ROOT / "data/bronze/public_dataset"
OUTPUT_DIR = ROOT / "data/silver/public_dataset/span_attributes"
OUTPUT_FILE = OUTPUT_DIR / "silver_span_attributes.parquet"

BATCH_SIZE = 200

SCHEMA = pa.schema([
    ("source_type", pa.string()),
    ("trace_id", pa.string()),
    ("span_id", pa.string()),
    ("session_id", pa.string()),
    ("operation_name", pa.string()),
    ("request_model", pa.string()),
    ("response_model", pa.string()),
    ("input_tokens", pa.int64()),
    ("output_tokens", pa.int64()),
    ("response_id", pa.string()),
    ("finish_reasons", pa.string()),
    ("tool_call_names", pa.string()),
    ("source_file", pa.string()),
    ("batch_id", pa.string()),
])


def extract_tool_calls(output):
    if output is None:
        return []

    if isinstance(output, str):
        try:
            output = json.loads(output)
        except json.JSONDecodeError:
            return []

    if isinstance(output, dict):
        output = [output]

    if not isinstance(output, list):
        return []

    names = []

    for message in output:
        if not isinstance(message, dict):
            continue

        for part in message.get("parts", []):
            if (
                isinstance(part, dict)
                and part.get("type") == "tool_call"
            ):
                name = part.get("name")
                if name:
                    names.append(name)

    return names


def transform():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(BRONZE_DIR.glob("*.parquet"))

    if not files:
        raise FileNotFoundError("No Bronze files found")

    if OUTPUT_FILE.exists():
        OUTPUT_FILE.unlink()

    writer = None
    batch = []
    total = 0

    try:
        for file_path in files:
            parquet_file = pq.ParquetFile(file_path)

            for record_batch in parquet_file.iter_batches(batch_size=20):
                for session in record_batch.to_pylist():
                    for span in session.get("spans") or []:
                        attrs = span.get("attributes") or {}

                        record = {
                            "source_type": session.get("source_type"),
                            "trace_id": span.get("trace_id"),
                            "span_id": span.get("span_id"),
                            "session_id": span.get("session_id"),
                            "operation_name": attrs.get(
                                "gen_ai.operation.name"
                            ),
                            "request_model": attrs.get(
                                "gen_ai.request.model"
                            ),
                            "response_model": attrs.get(
                                "gen_ai.response.model"
                            ),
                            "input_tokens": attrs.get(
                                "gen_ai.usage.input_tokens"
                            ),
                            "output_tokens": attrs.get(
                                "gen_ai.usage.output_tokens"
                            ),
                            "response_id": attrs.get(
                                "gen_ai.response.id"
                            ),
                            "finish_reasons": json.dumps(
                                attrs.get(
                                    "gen_ai.response.finish_reasons"
                                ),
                                ensure_ascii=False,
                                default=str,
                            ) if attrs.get(
                                "gen_ai.response.finish_reasons"
                            ) is not None else None,
                            "tool_call_names": json.dumps(
                                extract_tool_calls(
                                    attrs.get("gen_ai.output.messages")
                                ),
                                ensure_ascii=False,
                            ),
                            "source_file": session.get("source_file"),
                            "batch_id": session.get("batch_id"),
                        }

                        batch.append(record)

                        if len(batch) >= BATCH_SIZE:
                            table = pa.Table.from_pylist(
                                batch, schema=SCHEMA
                            )

                            if writer is None:
                                writer = pq.ParquetWriter(
                                    OUTPUT_FILE,
                                    SCHEMA,
                                    compression="snappy",
                                )

                            writer.write_table(table)
                            total += len(batch)
                            batch.clear()

                del record_batch

        if batch:
            table = pa.Table.from_pylist(batch, schema=SCHEMA)

            if writer is None:
                writer = pq.ParquetWriter(
                    OUTPUT_FILE,
                    SCHEMA,
                    compression="snappy",
                )

            writer.write_table(table)
            total += len(batch)
            batch.clear()

        if writer is None:
            pq.write_table(
                pa.Table.from_pylist([], schema=SCHEMA),
                OUTPUT_FILE,
                compression="snappy",
            )
        else:
            writer.close()
            writer = None

        print("========== SILVER ATTRIBUTES ==========")
        print(f"Files processed: {len(files)}")
        print(f"Attribute records: {total:,}")
        print(f"Output: {OUTPUT_FILE}")

    finally:
        if writer is not None:
            writer.close()


if __name__ == "__main__":
    transform()
