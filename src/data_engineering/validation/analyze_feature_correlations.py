from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]

FILE = (
    ROOT
    / "data/gold/public_dataset/session_features/session_features.parquet"
)


def main():
    df = pd.read_parquet(FILE)

    print("========== TOKEN CONSISTENCY ==========")

    token_check = (
        df["total_input_tokens"] + df["total_output_tokens"]
    ) == df["total_tokens"]

    print(f"Matching sessions: {token_check.sum()}")
    print(f"Different sessions: {(~token_check).sum()}")

    numeric = df.select_dtypes(include="number")

    print("\n========== CORRELATION MATRIX ==========")
    print(numeric.corr().round(2).to_string())

    print("\n========== FEATURE SKEWNESS ==========")
    print(numeric.skew().round(2).sort_values(ascending=False))

    print("\nFEATURE ANALYSIS COMPLETED")


if __name__ == "__main__":
    main()