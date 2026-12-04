from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]

FILE = (
    ROOT
    / "data/gold/public_dataset/session_features/session_features.parquet"
)


def main():
    df = pd.read_parquet(FILE)

    numeric = df.select_dtypes(include="number")

    print("========== DATASET OVERVIEW ==========")
    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")

    print("\n========== MISSING VALUES ==========")
    print(df.isnull().sum())

    print("\n========== NUMERIC FEATURES ==========")
    print(numeric.describe().round(2).T)

    print("\n========== CONSTANT FEATURES ==========")
    constant = [
        col for col in numeric.columns
        if numeric[col].nunique(dropna=False) <= 1
    ]
    print(constant)

    print("\n========== DUPLICATE NUMERIC FEATURES ==========")
    print(numeric.T.duplicated())

    print("\n========== PROFILING COMPLETED ==========")


if __name__ == "__main__":
    main()