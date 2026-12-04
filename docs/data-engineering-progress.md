# Data Engineering Pipeline — Bronze, Silver & Gold

## 1. Overview

This contribution implements the initial Data Engineering pipeline for the AI Agents Tracking & Observability Platform using the public Hugging Face dataset:

**Dataset:** `Exgentic/agent-llm-traces`

The objective is to ingest, validate, transform, and aggregate AI agent execution traces into structured analytical datasets that can support future monitoring and anomaly detection tasks.

At this stage, the pipeline has been implemented and validated using the public dataset. Live agent data integration will be added once the backend data collection component is available.

## 2. Data Source

- Source: Hugging Face — `Exgentic/agent-llm-traces`
- Format: Parquet
- Input files: 39 Parquet shards
- Sessions: 1,781
- Spans: 38,052

## 3. Bronze Layer — Raw Data Ingestion

Implemented using **Python and PyArrow**.

Main operations:
- Read the 39 source Parquet files.
- Preserve the original dataset fields and values.
- Add ingestion metadata:
  - `source_type`
  - `source_file`
  - `ingested_at`
  - `batch_id`
- Write the ingested data as Snappy-compressed Parquet files.

Output: `data/bronze/public_dataset/`

Validation:
- 39 raw files detected.
- 39 Bronze files generated.
- 1,781 sessions ingested.
- No ingestion validation errors.

## 4. Silver Layer — Data Transformation

The Silver layer separates the data into three structured datasets.

### 4.1 Sessions

Transforms session-level information into a normalized table.

Output: `data/silver/public_dataset/sessions/`

Records: **1,781 sessions**

Main fields include:
- `session_id`
- `source_type`
- `model`, `models`
- `benchmark`
- `harness`
- `total_tokens`
- `max_tokens`
- `source_file`
- `batch_id`

Unavailable source fields remain null rather than being artificially populated.

### 4.2 Spans

Transforms nested span records into a structured table.

Output: `data/silver/public_dataset/spans/`

Records: **38,052 spans**

Main operations:
- Extract span-level information.
- Preserve trace and session identifiers.
- Calculate `duration_ms` from valid start and end timestamps.
- Preserve source status codes.
- Use `(source_type, trace_id, span_id)` as the composite uniqueness key.

### 4.3 Span Attributes

Extracts analytical attributes from nested span data.

Output: `data/silver/public_dataset/span_attributes/`

Records: **38,052 attribute records**

Extracted information includes:
- Operation name.
- Request and response models.
- Input and output token counts.
- Response ID.
- Finish reasons.
- Tool call names.

Large input/output message payloads and tool definitions are not retained in this analytical table to avoid unnecessary storage of potentially sensitive content.

Tool call names are extracted from the LLM output messages. They represent tool call requests, not proof of successful tool execution.

## 5. Gold Layer — Analytical Aggregations

Three analytical datasets have been generated.

| Dataset | Records | Description |
|---|---:|---|
| `agent_sessions` | 1,781 | Session-level metrics and span counts |
| `agent_performance` | 10 | Aggregations by source type and operation name |
| `tool_usage` | 337 | Tool call request frequencies by tool name |

### Gold datasets

**agent_sessions**
- Session identifiers.
- Source type.
- Harness and benchmark.
- Token usage.
- Span count.

**agent_performance**
- Source type.
- Operation name.
- Span count.
- Average duration.
- Count of spans with status code 2.

Status code 2 is preserved as a numeric source code; its interpretation should be confirmed before treating it as an error.

**tool_usage**
- Tool name.
- Tool call count.

## 6. Data Quality and Validation

Validation scripts cover:
- Bronze file counts and schemas.
- Required session and span identifiers.
- Duplicate composite span keys.
- Session/span identifier consistency.
- Timestamp validity and chronological order.
- Non-negative token counts.
- Silver relationships and orphan records.
- Gold output file existence and basic integrity checks.

Validation scripts are available under:

`src/data_engineering/validation/`

## 7. Project Structure

```text
data/
├── raw/
│   └── public_dataset/
├── bronze/
│   └── public_dataset/
├── silver/
│   ├── public_dataset/
│   │   ├── sessions/
│   │   ├── spans/
│   │   └── span_attributes/
│   └── quarantine/
└── gold/
    └── public_dataset/
        ├── agent_sessions/
        ├── agent_performance/
        └── tool_usage/

src/data_engineering/
├── ingestion/
├── transformation/
└── validation/
```

Data files are excluded from Git to avoid committing large Parquet datasets. The pipeline code and documentation are version-controlled.

## 8. Current Status and Next Steps

Completed:
- Public dataset exploration.
- Bronze ingestion.
- Silver transformations.
- Gold aggregations.
- Initial validation scripts.

Next:
- Develop session-level ML features for anomaly detection.
- Integrate DVC and DagsHub.
- Integrate live agent telemetry once the backend collection component is ready.
- Extend the common pipeline to support both public and live data sources.

## MLOP-11 — Develop ML Features

### Objective

Transform the Gold analytical data into session-level numerical features
for downstream machine learning tasks, including anomaly detection.

### Implementation

1. Built session-level features by combining Silver sessions, spans,
   and span attributes.
2. Calculated span duration from start and end timestamps.
3. Aggregated duration statistics per session:
   - Average duration
   - Maximum duration
   - Total span duration
   - 95th percentile duration
4. Aggregated token usage and tool-call information per session.
5. Added session-level indicators such as span count, status code 2
   count, and number of unique models.
6. Profiled feature distributions, missing values, duplicate features,
   correlations, and skewness.
7. Prepared a numerical dataset for downstream ML experiments by
   selecting 11 features and applying log1p to 8 skewed features.

### Output

- `session_features.parquet`: 1,781 sessions with session-level
  features and descriptive metadata.
- `session_ml_features.parquet`: 1,781 sessions with 11 numerical
  features prepared for ML.

### Validation

- 1,781 unique sessions.
- No missing values in the prepared ML features.
- No invalid or infinite numerical values.
- No negative feature values.
- Session token totals match the sum of input and output tokens.
- All 38,052 spans have calculable durations.
- Feature preparation validation passed.

### Scope

This task covers data engineering and feature preparation.
Model training, hyperparameter tuning, anomaly detection evaluation,
and ML experiment tracking are handled by the ML/MLOps workstream.

### Data scope

The current implementation uses the public Exgentic agent traces
dataset. Integration and validation with live-agent telemetry will
follow when the backend data collection pipeline is available.
