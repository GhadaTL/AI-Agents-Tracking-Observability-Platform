
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]

FILE = (
    ROOT
    / "data/gold/public_dataset/ml_features/session_ml_features.parquet"
)

FEATURES = [
    "span_count",
    "avg_duration_ms",
    "max_duration_ms",
    "total_duration_ms",
    "p95_duration_ms",
    "total_input_tokens",
    "total_output_tokens",
    "tool_call_count",
    "unique_tools_count",
    "status_code_2_count",
    "unique_models_count",
]


def main():
    df = pd.read_parquet(FILE)

    X = df[FEATURES]

    print("========== ML FEATURES VALIDATION ==========")
    print(f"Rows: {len(df):,}")
    print(f"Features: {len(FEATURES)}")

    assert len(df) == 1781
    assert df["session_id"].is_unique
    assert not X.isnull().any().any()
    assert np.isfinite(X.to_numpy()).all()
    assert (X >= 0).all().all()

    print("Missing values: 0")
    print("Invalid numerical values: 0")
    print("Negative values: 0")

    print("\nML FEATURES VALIDATION PASSED")


if __name__ == "__main__":
    main()
