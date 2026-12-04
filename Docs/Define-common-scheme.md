# AI Agents Tracking & Observability Platform

## Common Data Schema — README

## 1. Project Overview

The objective of this project is to develop an end-to-end platform for tracking, monitoring, and analyzing AI agent executions.

The platform collects execution data from different sources, validates and stores this information, and makes it available for monitoring and further analysis.

This document defines a common data schema organized into three levels:

1. **Session**: describes the overall execution context of an AI agent.
2. **Span**: represents an individual operation performed during an execution.
3. **Attributes**: contains additional details associated with a span, such as LLM interactions and tool execution information.

The common schema is designed to support both:

- **Public dataset traces** used as historical data for analysis and model training.
- **Live agent traces** collected from instrumented agents and used for testing and monitoring.

The schema is based on the team's initial schema proposal and includes additional fields required to identify the origin of the data and preserve information available in the public traces.

---

## 2. Data Sources

The platform supports two main data sources.

| Source | Description | Main use |
|---|---|---|
| `public_dataset` | Historical agent execution traces obtained from a public dataset, such as `Exgentic/agent-llm-traces` | Historical analysis and model training |
| `live_agent` | Execution traces collected from agents integrated with our platform through instrumentation and the collection API | Testing, monitoring, and analysis of live executions |

### 2.1 Source identification

The `source_type` field identifies where a session comes from.

It is important to distinguish the **data source** from its **usage**. For example, a public dataset may be used for training and live traces may be used for testing, but the source identifier should describe the origin of the trace rather than its training or testing purpose.

The values proposed for `source_type` are:

- `public_dataset`
- `live_agent`

If additional sources are integrated later, new values can be added.

---

## 3. Common Data Schema

The common schema is organized into three levels: Session, Span, and Attributes.

Not every source is expected to provide every field. Fields that are unavailable or not applicable for a source may be nullable. Each source must be mapped to the common schema while preserving the information that it actually provides.

### 3.1 Session Level

A session represents one complete execution context of an AI agent. It groups all the operations belonging to the same execution.

| Feature | Type | Required | Description |
|---|---|---:|---|
| `session_id` | String | Yes | Unique identifier of the session in the common schema |
| `source_type` | String | Yes | Origin of the data: `public_dataset` or `live_agent` |
| `agent_id` | String / Null | No | Identifier of the agent, when available |
| `agent_name` | String / Null | No | Name of the agent, when available |
| `framework` | String / Null | No | Framework used by the agent, when available |
| `model` | String / Null | No | Primary LLM model used, when identifiable |
| `models` | List of Strings / Null | No | Models associated with the session; supports sessions involving multiple models |
| `task_type` | String / Null | No | Category of the task performed |
| `benchmark` | String / Null | No | Benchmark associated with the execution, when applicable |
| `harness` | String / Null | No | Agent execution harness or environment, when available |
| `start_time` | Timestamp / Null | No | Session start time, when provided by the source |
| `end_time` | Timestamp / Null | No | Session end time, when provided by the source |
| `status` | String / Null | No | Overall session status |
| `total_tokens` | Integer / Null | No | Total token consumption, when provided or reliably calculated |
| `max_tokens` | Integer / Null | No | Maximum token limit configured for the session, when available |
| `collected_at` | Timestamp / Null | No | Date and time when the source collected the session data |

**Notes:**

- `source_type` is required because every record must be traceable to its origin.
- `models` is a list to support sessions that use more than one model. The `model` field can be used when a single primary model is identified.
- `framework` and `harness` should not automatically be treated as synonyms. They may describe different aspects of the execution environment.
- `benchmark` is optional because live executions do not necessarily belong to a benchmark.
- Session timestamps should only be populated when the source provides reliable values. A collection timestamp must not be assumed to be the session start or end time.
- Fields that cannot be obtained from a source should remain null rather than being invented.

### 3.2 Span Level

A span represents one individual operation performed during an agent's execution.

An execution may contain several operations, for example:

- An LLM call.
- A tool call.
- A tool execution.
- A data retrieval operation.
- Another internal operation.

| Feature | Type | Required | Description |
|---|---|---:|---|
| `trace_id` | String | Yes | Identifier of the complete execution trace |
| `span_id` | String | Yes | Identifier of the operation within its trace |
| `parent_span_id` | String / Null | No | Identifier of the parent operation, if available |
| `session_id` | String | Yes | Identifier of the associated session |
| `name` | String | No | Name of the operation |
| `kind` | String / Null | No | Span kind or category, when provided by the source |
| `type` | String / Null | No | Operation type, for example `llm_call` or `tool_call` |
| `start_time` | Timestamp | No | Operation start time |
| `end_time` | Timestamp / Null | No | Operation end time; may be null while the operation is running |
| `duration_ms` | Float / Null | No | Operation duration in milliseconds |
| `status` | String / Null | No | Operation status, such as `OK` or `ERROR` |
| `error_message` | String / Null | No | Error description, if an error occurred |

**Notes:**

- The fields `name`, `kind`, and `type` are kept separately because they represent distinct information:
  - `name` describes the operation's name.
  - `kind` describes the span kind or category.
  - `type` describes the operation type, such as an LLM call.
- `parent_span_id` is optional because not every source provides parent-child span relationships.
- `duration_ms` can be calculated from `start_time` and `end_time` when both timestamps are available and valid.
- A span is uniquely identified by the combination `(trace_id, span_id)`. If identifiers may overlap across data sources in a shared storage layer, `source_type` should also be considered in the uniqueness scope.
- The schema should preserve source values and map them consistently; it should not invent values for missing fields.

### 3.3 Attributes Level

Attributes contain additional information associated with a span. They provide details about LLM requests and responses, token consumption, and tool interactions.

Attributes are flexible because not every operation contains the same information. They can be stored in a JSON/JSONB structure or in a dedicated related table.

| Attribute | Type | Description |
|---|---|---|
| `gen_ai.operation.name` | String / Null | Name of the LLM operation |
| `gen_ai.request.model` | String / Null | Model requested |
| `gen_ai.response.model` | String / Null | Model that generated the response |
| `gen_ai.usage.input_tokens` | Integer / Null | Number of input tokens |
| `gen_ai.usage.output_tokens` | Integer / Null | Number of output tokens |
| `gen_ai.response.id` | String / Null | Identifier of the LLM response |
| `gen_ai.response.finish_reasons` | List / Null | Reasons why the generation finished |
| `gen_ai.input.messages` | JSON / Null | Input messages sent to the model |
| `gen_ai.output.messages` | JSON / Null | Messages generated by the model |
| `gen_ai.tool.definitions` | JSON / Null | Tool definitions available to the model, when provided |
| `tool.name` | String / Null | Name of the tool involved |
| `tool.execution.status` | String / Null | Result or status of the actual tool execution |
| `tool.execution.duration_ms` | Float / Null | Duration of the tool execution in milliseconds |

**Notes:**

- An LLM call may contain model information, messages, and token usage.
- A tool-related span may contain tool information and execution status.
- Tool definitions describe tools made available to the model; they do not prove that a tool was called.
- A tool call request and an actual tool execution are different events. A request from the LLM does not, by itself, prove that the tool executed successfully.
- Optional attributes may be null or absent when they are not provided by the source.

---

## 4. Relationship Between the Schema Levels

The three levels are connected as follows:

- A **Session** groups all operations performed during one agent execution.
- A **Trace** represents the execution flow and connects related spans.
- A **Span** represents one individual operation within a trace.
- **Attributes** provide additional details about a specific span.

### Example

An agent receives a user request and performs the following operations:

1. Starts a session.
2. Sends a request to an LLM.
3. The LLM requests the execution of a search tool.
4. The search tool executes and returns a result.
5. The LLM processes the result and generates a final answer.
6. The session ends.

Each operation can be represented by a separate span. The spans are associated with the same session and trace, and their attributes provide additional details about the LLM and tool interactions.

---

## 5. Data Collection Architecture

The proposed live data collection architecture allows instrumented AI agents to send execution information to the platform.

### 5.1 Collection Workflow

```text
AI Agent
   |
   v
Python SDK / Instrumentation
   |
   v
FastAPI Ingestion API
   |
   v
Pydantic Validation
   |
   v
Business Validation
   |
   v
PostgreSQL Database
```

### 5.2 Components

**1. AI Agents**

Different agents can be integrated into the platform, even if they use different frameworks or models.

**2. Python SDK / Instrumentation**

The SDK provides a standardized way for agents to send their execution information.

It can capture relevant events such as:

- Session start and end.
- LLM requests and responses.
- Tool call requests and executions.
- Operation durations.
- Errors and execution status.

**3. FastAPI**

FastAPI exposes API endpoints that receive execution events sent by instrumented agents.

**4. Pydantic Validation**

Pydantic validates the structure and data types of incoming requests.

**5. Business Validation**

Additional rules verify the consistency of the received information, such as timestamps, identifiers, and token counts.

**6. PostgreSQL**

Validated live execution information is stored in the database for future monitoring, analysis, and visualization.

### 5.3 Analytical Data Ingestion

The public dataset and the live-agent data are mapped to the common schema before being used together in the analytical pipeline.

- Public dataset files are loaded from their source files into the analytical data pipeline.
- Live-agent records can be obtained from the collection database and loaded into the analytical pipeline.
- Both sources are mapped to the same logical Session, Span, and Attributes structure.
- Source-specific fields that are not available for the other source remain nullable.

The operational collection flow and the analytical data pipeline are related but distinct responsibilities.

---

## 6. Data Validation Rules

To maintain data quality and consistency, the following rules should be considered:

- Required identifiers such as `session_id`, `trace_id`, and `span_id` must be provided.
- `source_type` must contain a recognized source value, initially `public_dataset` or `live_agent`.
- Token counts and operation durations must be non-negative.
- The end time must not be earlier than the start time.
- Timestamps should follow a consistent UTC format (ISO 8601).
- Span identifiers should be unique within their corresponding trace.
- Status and operation types should follow agreed values where controlled vocabularies are used.
- Optional fields should accept null values when they are not applicable or unavailable from the source.
- Duplicate events should be handled to avoid storing the same execution information multiple times.
- `duration_ms` should be checked against timestamps when both are available.
- The number of models in `models` should be consistent with the source information.

---

## 7. Design Considerations

### 7.1 Different Agent Frameworks

Agents may use different frameworks, models, and execution structures.

The common schema provides a standardized representation of their execution information without requiring every agent or source to provide every field.

### 7.2 Source Compatibility

The public dataset and live agents may expose different fields.

The common schema therefore acts as a shared structure:

- Fields available in both sources are mapped consistently.
- Source-specific fields are retained when relevant.
- Fields unavailable from a source remain null.
- Mapping must preserve the meaning of the original source fields.

### 7.3 Flexible Attributes

Not every operation contains the same information. Attributes should therefore support flexible JSON/JSONB storage or an equivalent structure.

### 7.4 Tool Calls vs. Tool Executions

It is important to distinguish between:

- **Tool call request:** The LLM requests the use of a specific tool.
- **Tool execution:** The tool actually runs and returns a result or an error.

These two events represent different stages and should not be confused.

### 7.5 Running Executions

An execution may still be in progress when an event is collected. Therefore, `end_time` can be null until the operation or session is completed.

### 7.6 Data Privacy

Input messages, output messages, tool arguments, and tool results may contain sensitive information.

A privacy mechanism should be considered to remove or mask sensitive data before storage. Access to raw message content should be restricted to what is necessary for the project.

---

## 8. Proposed Database Organization

A possible relational organization in PostgreSQL is:

| Table | Purpose |
|---|---|
| `sessions` | Stores general information about agent executions, including `source_type` and session-level metadata |
| `spans` | Stores individual operations, their identifiers, timestamps, status, and relationships |
| `span_attributes` | Stores additional operation-specific attributes |

The `sessions` table is linked to `spans` through `session_id`.

The `span_attributes` table is linked to `spans` through the corresponding span identifier and trace.

A composite uniqueness constraint on `(trace_id, span_id)` can ensure that a span is uniquely identified within its trace. If the database stores multiple sources whose identifiers may overlap, the uniqueness scope should also account for the source.

---

## 9. Responsibilities and Next Steps

The common schema supports collaboration between data collection and data engineering.

- **Backend / Data Collection:** instruments live agents, captures execution events, validates incoming payloads, and stores live data in PostgreSQL.
- **Data Engineering:** loads the public dataset and makes live data available to the analytical pipeline, maps both sources to the common schema, and prepares the data for downstream analysis.
- **ML / MLOps:** uses the prepared data for model development, evaluation, and experiment tracking.
- **Frontend / Monitoring / DevOps:** provides visual monitoring and supports deployment and platform observability.

The next steps are to validate this common schema with the project team, agree on field types and required/optional rules, define the source-to-schema mappings, and then implement the collection and analytical ingestion workflows.

---

## 10. Conclusion

This common schema provides a consistent structure for representing AI agent executions from public datasets and live agents.

By organizing the information into Sessions, Spans, and Attributes, the platform can:

- Track complete agent executions.
- Identify the source of each execution.
- Monitor individual operations.
- Measure execution durations and token consumption.
- Identify errors and failed operations.
- Analyze LLM interactions and tool executions.
- Prepare structured data for monitoring and further analysis.

The schema is a shared contract between data collection and data engineering. It should be validated by the project team before implementation. Not all fields are expected to be available from every source; unavailable fields remain nullable rather than being fabricated.
