# scripts/apriori.py

import json
from itertools import combinations
from pathlib import Path
from typing import Dict, Iterable, List, Set, FrozenSet, Tuple

import pandas as pd


# -------------------------------
# Configuration
# -------------------------------
MIN_SUPPORT = 0.15      # e.g. itemset must appear in at least 15% of transactions
MIN_CONFIDENCE = 0.3   # e.g. rules must have >= 30% confidence


# -------------------------------
# Data loading
# -------------------------------

def load_clean_transactions(jsonl_path: str) -> List[FrozenSet[str]]:
    """
    Load cleaned transactions from a JSON-lines file.

    Each line is expected to be a JSON object with:
        {
            "TransactionID": int,
            "Items": ["Notebook", "Pen", ...]
        }

    Returns
    -------
    List[FrozenSet[str]]
        List of transactions, each as a frozenset of item names.
    """
    path = Path(jsonl_path)
    if not path.exists():
        raise FileNotFoundError(f"Cleaned transactions file not found: {path}")

    transactions: List[FrozenSet[str]] = []

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            obj = json.loads(line)
            items = obj.get("Items", [])
            # Convert each transaction to an immutable set
            transactions.append(frozenset(items))

    if not transactions:
        raise ValueError("No transactions loaded from cleaned file.")

    return transactions


# -------------------------------
# Apriori Core
# -------------------------------

def calculate_support(
    itemsets: Iterable[FrozenSet[str]],
    transactions: List[FrozenSet[str]],
) -> Dict[FrozenSet[str], float]:
    """
    Calculate support for each candidate itemset.

    Support(X) = count(X in transactions) / total_transactions
    """
    support_counts: Dict[FrozenSet[str], int] = {itemset: 0 for itemset in itemsets}
    num_transactions = len(transactions)

    for transaction in transactions:
        for itemset in support_counts.keys():
            if itemset.issubset(transaction):
                support_counts[itemset] += 1

    support: Dict[FrozenSet[str], float] = {
        itemset: count / num_transactions
        for itemset, count in support_counts.items()
    }

    return support


def generate_candidate_itemsets(
    prev_frequent_itemsets: Set[FrozenSet[str]],
    k: int,
) -> Set[FrozenSet[str]]:
    """
    Generate candidate itemsets C_k from frequent itemsets L_{k-1}.

    Standard Apriori join + prune:
    - Join itemsets of size k-1 to create candidates of size k.
    - Prune candidates whose (k-1)-subsets are not all frequent.
    """
    candidates: Set[FrozenSet[str]] = set()
    prev_itemsets_list = list(prev_frequent_itemsets)

    # Join step
    for i in range(len(prev_itemsets_list)):
        for j in range(i + 1, len(prev_itemsets_list)):
            union_set = prev_itemsets_list[i] | prev_itemsets_list[j]
            if len(union_set) == k:
                candidates.add(union_set)

    # Prune step: remove candidates with any (k-1)-subset not in prev_frequent_itemsets
    pruned_candidates: Set[FrozenSet[str]] = set()
    for candidate in candidates:
        all_subsets_frequent = True
        for subset in combinations(candidate, k - 1):
            if frozenset(subset) not in prev_frequent_itemsets:
                all_subsets_frequent = False
                break
        if all_subsets_frequent:
            pruned_candidates.add(candidate)

    return pruned_candidates


def apriori(
    transactions: List[FrozenSet[str]],
    min_support: float,
) -> Dict[FrozenSet[str], float]:
    """
    Run the Apriori algorithm to find all frequent itemsets.

    Returns
    -------
    Dict[FrozenSet[str], float]
        Mapping from frequent itemset -> support
    """
    # 1. Generate C1: all unique items
    item_counts: Dict[str, int] = {}
    for transaction in transactions:
        for item in transaction:
            item_counts[item] = item_counts.get(item, 0) + 1

    num_transactions = len(transactions)
    # L1: single-item frequent itemsets
    frequent_itemsets: Dict[FrozenSet[str], float] = {}

    current_frequent_itemsets: Set[FrozenSet[str]] = set()
    for item, count in item_counts.items():
        support = count / num_transactions
        if support >= min_support:
            itemset = frozenset([item])
            frequent_itemsets[itemset] = support
            current_frequent_itemsets.add(itemset)

    k = 2
    # 2. Iteratively build larger itemsets
    while current_frequent_itemsets:
        # Generate candidate itemsets C_k
        candidate_itemsets = generate_candidate_itemsets(current_frequent_itemsets, k)

        if not candidate_itemsets:
            break

        # Calculate support for candidates
        candidate_support = calculate_support(candidate_itemsets, transactions)

        # Filter by min_support to get L_k
        current_frequent_itemsets = set()
        for itemset, support in candidate_support.items():
            if support >= min_support:
                frequent_itemsets[itemset] = support
                current_frequent_itemsets.add(itemset)

        k += 1

    return frequent_itemsets


# -------------------------------
# Association Rules
# -------------------------------

def generate_association_rules(
    frequent_itemsets: Dict[FrozenSet[str], float],
    min_confidence: float,
) -> List[Dict]:
    """
    Generate association rules of the form A -> B
    from frequent itemsets.

    For each frequent itemset I with |I| >= 2, consider all non-empty
    proper subsets A of I. For each A, define B = I \ A and compute:

        support(I)
        confidence(A -> B) = support(I) / support(A)
        lift(A -> B) = confidence / support(B)
    """
    rules: List[Dict] = []

    # Precompute for convenience
    support_lookup = frequent_itemsets

    for itemset, support_itemset in frequent_itemsets.items():
        if len(itemset) < 2:
            continue  # No rules from singletons

        items = list(itemset)
        # All non-empty proper subsets of itemset
        for r in range(1, len(items)):
            for antecedent_tuple in combinations(items, r):
                antecedent = frozenset(antecedent_tuple)
                consequent = itemset - antecedent

                if not consequent:
                    continue

                support_antecedent = support_lookup.get(antecedent)
                support_consequent = support_lookup.get(consequent)

                # We only consider rules whose antecedent AND consequent are frequent
                if support_antecedent is None or support_consequent is None:
                    continue

                confidence = support_itemset / support_antecedent
                if confidence < min_confidence:
                    continue

                lift = confidence / support_consequent

                rules.append(
                    {
                        "antecedent": antecedent,
                        "consequent": consequent,
                        "support": support_itemset,
                        "confidence": confidence,
                        "lift": lift,
                        "antecedent_size": len(antecedent),
                        "consequent_size": len(consequent),
                    }
                )

    return rules


# -------------------------------
# Saving Results
# -------------------------------

def itemset_to_string(itemset: FrozenSet[str]) -> str:
    """
    Convert a set of items to a string representation for CSV.

    Example:
        frozenset({'Pen', 'Notebook'}) -> "Notebook;Pen"
    """
    return ";".join(sorted(itemset))


def save_frequent_itemsets(
    frequent_itemsets: Dict[FrozenSet[str], float],
    output_path: str,
) -> None:
    """
    Save frequent itemsets to a CSV file.

    Columns:
        itemset, itemset_size, support
    """
    records = []
    for itemset, support in frequent_itemsets.items():
        records.append(
            {
                "itemset": itemset_to_string(itemset),
                "itemset_size": len(itemset),
                "support": support,
            }
        )

    df = pd.DataFrame(records)
    df.sort_values(
        by=["itemset_size", "support"],
        ascending=[True, False],
        inplace=True,
    )

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def save_association_rules(rules: List[Dict], output_path: str) -> None:
    """
    Save association rules to a CSV file.

    Columns:
        antecedent, consequent, support, confidence, lift,
        antecedent_size, consequent_size
    """
    if not rules:
        print("No association rules to save (rules list is empty).")
        # Create an empty CSV with the expected columns, just for consistency
        empty_df = pd.DataFrame(
            columns=[
                "antecedent",
                "consequent",
                "support",
                "confidence",
                "lift",
                "antecedent_size",
                "consequent_size",
            ]
        )
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        empty_df.to_csv(path, index=False)
        return  # IMPORTANT: stop here

    records = []
    for rule in rules:
        records.append(
            {
                "antecedent": itemset_to_string(rule["antecedent"]),
                "consequent": itemset_to_string(rule["consequent"]),
                "support": rule["support"],
                "confidence": rule["confidence"],
                "lift": rule["lift"],
                "antecedent_size": rule["antecedent_size"],
                "consequent_size": rule["consequent_size"],
            }
        )

    df = pd.DataFrame(records)
    df.sort_values(
        by=["lift", "confidence", "support"],
        ascending=[False, False, False],
        inplace=True,
    )

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)



# -------------------------------
# Main
# -------------------------------

def main(
    input_jsonl: str = "data/processed/cleaned_transactions.jsonl",
    output_itemsets: str = "results/frequent_itemsets.csv",
    output_rules: str = "results/association_rules.csv",
) -> None:
    """
    End-to-end Apriori pipeline:

    1. Load cleaned transactions
    2. Run Apriori to find frequent itemsets
    3. Generate association rules
    4. Save results to CSV files
    """
    print(f"Loading cleaned transactions from: {input_jsonl}")
    transactions = load_clean_transactions(input_jsonl)
    print(f"Loaded {len(transactions)} transactions.")

    print(f"Running Apriori with min_support={MIN_SUPPORT}...")
    frequent_itemsets = apriori(transactions, MIN_SUPPORT)
    print(f"Found {len(frequent_itemsets)} frequent itemsets.")

    print(f"Generating association rules with min_confidence={MIN_CONFIDENCE}...")
    rules = generate_association_rules(frequent_itemsets, MIN_CONFIDENCE)
    print(f"Generated {len(rules)} association rules.")

    print(f"Saving frequent itemsets to: {output_itemsets}")
    save_frequent_itemsets(frequent_itemsets, output_itemsets)

    print(f"Saving association rules to: {output_rules}")
    save_association_rules(rules, output_rules)

    print("Apriori pipeline finished.")


if __name__ == "__main__":
    main()
