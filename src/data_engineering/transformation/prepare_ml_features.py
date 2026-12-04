
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]

INPUT_FILE = (
    ROOT
    / "data/gold/public_dataset/session_features/session_features.parquet"
)

OUTPUT_DIR = ROOT / "data/gold/public_dataset/ml_features"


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

# Features with strongly right-skewed distributions
LOG_FEATURES = [
    "avg_duration_ms",
    "max_duration_ms",
    "total_duration_ms",
    "p95_duration_ms",
    "total_input_tokens",
    "total_output_tokens",
    "tool_call_count",
    "status_code_2_count",
]


def main():
    print("Loading session features...")

    df = pd.read_parquet(INPUT_FILE)

    # Keep session IDs separately for traceability
    session_ids = df["session_id"].copy()

    # Select the 11 numerical features
    X = df[FEATURES].copy()

    # Validate input values
    if X.isnull().any().any():
        raise ValueError("Missing values detected in ML features")

    if (X < 0).any().any():
        raise ValueError("Negative values detected in ML features")

    # Apply log1p to highly skewed features
    X[LOG_FEATURES] = np.log1p(X[LOG_FEATURES])

    # Verify transformed data
    if not np.isfinite(X.to_numpy()).all():
        raise ValueError("Invalid numerical values after transformation")

    # Save prepared dataset
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = OUTPUT_DIR / "session_ml_features.parquet"

    X.insert(0, "session_id", session_ids)

    X.to_parquet(
        output_file,
        index=False,
        compression="snappy",
    )

    print("\n========== ML FEATURES PREPARATION ==========")
    print(f"Sessions: {len(X):,}")
    print(f"Features: {len(FEATURES)}")
    print(f"Log-transformed features: {len(LOG_FEATURES)}")
    print(f"Output: {output_file}")

    print("\nPrepared feature sample:")
    print(X.head().to_string(index=False))

    print("\nML FEATURES PREPARATION COMPLETED")


if __name__ == "__main__":
    main()
