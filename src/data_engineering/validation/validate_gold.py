
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
GOLD = ROOT / "data/gold/public_dataset"

FILES = {
    "agent_sessions": GOLD / "agent_sessions/agent_sessions.parquet",
    "agent_performance": GOLD / "agent_performance/agent_performance.parquet",
    "tool_usage": GOLD / "tool_usage/tool_usage.parquet",
}

def main():
    print("========== GOLD VALIDATION ==========")

    for name, path in FILES.items():
        if not path.exists():
            raise FileNotFoundError(path)

        table = pq.read_table(path)
        print(f"\n{name}")
        print(f"Rows: {table.num_rows:,}")
        print(f"Columns: {table.column_names}")

    sessions = pq.read_table(FILES["agent_sessions"]).to_pylist()
    tools = pq.read_table(FILES["tool_usage"]).to_pylist()

    session_ids = [row["session_id"] for row in sessions]
    tool_names = [row["tool_name"] for row in tools]

    assert len(session_ids) == len(set(session_ids)), "Duplicate sessions"
    assert all(name for name in tool_names), "Missing tool names"
    assert all(row["tool_call_count"] > 0 for row in tools)

    print("\nGOLD VALIDATION PASSED")

if __name__ == "__main__":
    main()
