# scripts/load_data.py

from pathlib import Path
from typing import Set

import pandas as pd


EXPECTED_COLUMNS: Set[str] = {"TransactionID", "Items"}


def load_raw_transactions(csv_path: str) -> pd.DataFrame:
    """
    Load the raw CSV file containing transactions.

    Parameters
    ----------
    csv_path : str
        Path to the raw CSV file (e.g. 'data/raw/day1.csv').

    Returns
    -------
    pd.DataFrame
        DataFrame with at least the columns: TransactionID, Items.

    Raises
    ------
    FileNotFoundError
        If the CSV file does not exist.
    ValueError
        If required columns are missing.
    """
    path = Path(csv_path)

    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    df = pd.read_csv(path)

    missing = EXPECTED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(
            f"Missing required columns in {path}: {missing}. "
            f"Expected columns: {EXPECTED_COLUMNS}"
        )

    return df


if __name__ == "__main__":
    # Simple manual test
    raw_path = "data/raw/day1.csv"
    df_raw = load_raw_transactions(raw_path)
    print(f"Loaded {len(df_raw)} raw transactions from {raw_path}")
    print(df_raw.head())
