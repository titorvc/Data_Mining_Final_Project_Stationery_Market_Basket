import json
from pathlib import Path
from typing import List, Dict

import pandas as pd

from .load_data import load_raw_transactions


def clean_items_column(items_str: str) -> List[str]:
    """
    Clean a raw 'Items' string and return a list of item names.

    Examples
    --------
    "Notebook,Pen,Highlighter" -> ["Notebook", "Pen", "Highlighter"]
    "Pencil, Markers, Colored Paper" -> ["Pencil", "Markers", "Colored Paper"]
    "Binder,Glue Stick,Ruler," -> ["Binder", "Glue Stick", "Ruler"]
    """
    if not isinstance(items_str, str):
        return []

    # Split by comma and strip whitespace
    parts = [part.strip() for part in items_str.split(",")]

    # Remove empty strings (e.g. caused by trailing comma)
    items = [p for p in parts if p]

    return items


def clean_transactions(df_raw: pd.DataFrame) -> List[Dict]:
    """
    Clean raw transactions DataFrame and return a list of dicts with:
    {
        "TransactionID": int,
        "Items": [item1, item2, ...]
    }

    Transactions with no valid items are removed.
    """
    cleaned_records: List[Dict] = []

    for _, row in df_raw.iterrows():
        transaction_id = int(row["TransactionID"])
        raw_items = row["Items"]

        items = clean_items_column(raw_items)

        # Skip transactions with no valid items
        if not items:
            continue

        cleaned_records.append(
            {
                "TransactionID": transaction_id,
                "Items": items,
            }
        )

    return cleaned_records


def save_as_jsonlines(records: List[Dict], output_path: str) -> None:
    """
    Save a list of dictionaries as a JSON-lines file.

    Each line will be a valid JSON object.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        for record in records:
            json.dump(record, f)
            f.write("\n")


def main(
    input_csv: str = "data/raw/day1.csv",
    output_jsonl: str = "data/processed/cleaned_transactions.jsonl",
) -> None:
    """
    End-to-end cleaning step:
    - Load raw transactions from CSV
    - Clean items
    - Save as JSON-lines
    """
    print(f"Loading raw data from: {input_csv}")
    df_raw = load_raw_transactions(input_csv)

    print("Cleaning transactions...")
    cleaned_records = clean_transactions(df_raw)

    if not cleaned_records:
        raise ValueError("No valid transactions after cleaning.")

    print(f"Saving {len(cleaned_records)} cleaned transactions to: {output_jsonl}")
    save_as_jsonlines(cleaned_records, output_jsonl)
    print("Done.")


if __name__ == "__main__":
    main()
