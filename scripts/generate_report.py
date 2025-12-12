
from pathlib import Path
from typing import Optional

import pandas as pd


FREQUENT_ITEMSETS_PATH = "results/frequent_itemsets.csv"
ASSOCIATION_RULES_PATH = "results/association_rules.csv"
SUMMARY_REPORT_PATH = "results/summary_report.md"   # ← Markdown output


def load_frequent_itemsets(path: str = FREQUENT_ITEMSETS_PATH) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Frequent itemsets file not found: {p}")
    return pd.read_csv(p)


def load_association_rules(path: str = ASSOCIATION_RULES_PATH) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        print(f"Association rules file not found: {p}")
        return pd.DataFrame()
    return pd.read_csv(p)


def get_top(df: pd.DataFrame, size: int, top_n: int = 5):
    subset = df[df["itemset_size"] == size].copy()
    subset.sort_values(by="support", ascending=False, inplace=True)
    return subset.head(top_n)


def get_top_rules(df_rules: pd.DataFrame, top_n: int = 5, sort_by: str = "lift"):
    if df_rules.empty:
        return df_rules
    df_sorted = df_rules.sort_values(by=sort_by, ascending=False).copy()
    return df_sorted.head(top_n)


def format_itemset(itemset_str: str) -> str:
    items = itemset_str.split(";")
    return ", ".join(items)


def format_rule_md(row: pd.Series) -> str:
    antecedent = format_itemset(row["antecedent"])
    consequent = format_itemset(row["consequent"])
    return (
        f"- **{antecedent} → {consequent}**  \n"
        f"  Support: `{row['support']:.3f}` • "
        f"Confidence: `{row['confidence']:.3f}` • "
        f"Lift: `{row['lift']:.3f}`"
    )


def generate_summary_report(
    frequent_itemsets_path: str = FREQUENT_ITEMSETS_PATH,
    association_rules_path: str = ASSOCIATION_RULES_PATH,
    output_path: str = SUMMARY_REPORT_PATH,
    top_n: int = 5,
) -> None:

    df_itemsets = load_frequent_itemsets(frequent_itemsets_path)
    df_rules = load_association_rules(association_rules_path)

    top_items = get_top(df_itemsets, size=1, top_n=top_n)
    top_pairs = get_top(df_itemsets, size=2, top_n=top_n)
    top_triples = get_top(df_itemsets, size=3, top_n=top_n)
    top_rules = get_top_rules(df_rules, top_n=top_n)

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:

        f.write("# 🛒 Daily Market Basket Analysis Report (Stationery Shop)\n\n")

        f.write("This report summarizes the key insights extracted from the Apriori algorithm using the daily transaction data.\n\n")

        # Frequent Items
        f.write("## 📌 Top Frequent Individual Items\n")
        if not top_items.empty:
            for _, row in top_items.iterrows():
                f.write(f"- **{format_itemset(row['itemset'])}** — Support: `{row['support']:.3f}`\n")
        else:
            f.write("_No frequent individual items found._\n")
        f.write("\n")

        # Frequent Pairs
        f.write("## 🔗 Top Frequent Item Pairs\n")
        if not top_pairs.empty:
            for _, row in top_pairs.iterrows():
                f.write(f"- **{format_itemset(row['itemset'])}** — Support: `{row['support']:.3f}`\n")
        else:
            f.write("_No frequent pairs found._\n")
        f.write("\n")

        # Frequent Triples
        f.write("## 🔢 Top Frequent Item Triples\n")
        if not top_triples.empty:
            for _, row in top_triples.iterrows():
                f.write(f"- **{format_itemset(row['itemset'])}** — Support: `{row['support']:.3f}`\n")
        else:
            f.write("_No frequent triples found._\n")
        f.write("\n")

        # Association Rules
        f.write("## 🔮 Top Association Rules (sorted by Lift)\n")
        if not df_rules.empty and not top_rules.empty:
            for _, row in top_rules.iterrows():
                f.write(format_rule_md(row) + "\n")
        else:
            f.write("_No association rules were generated for this dataset._\n")

        f.write("\n---\nReport generated automatically by the Apriori pipeline.\n")

    print(f"Markdown summary report saved to: {output_path}")


def main():
    generate_summary_report()


if __name__ == "__main__":
    main()
