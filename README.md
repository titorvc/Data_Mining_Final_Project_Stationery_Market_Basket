# Stationery Market Basket Analysis with Airflow and Apriori

This repository contains the final project for the **Data Mining** course.  
The goal is to build a small end-to-end data pipeline for a **stationery shop** that performs **market basket analysis** using the Apriori algorithm and orchestrates the whole process with **Apache Airflow**.

---

## 1. Business Problem

A small stationery shop wants to understand which products tend to be purchased together in the same transaction.  
With this information, the owner can:

- design product bundles,
- improve shelf layout (placing related items together),
- and create cross-selling promotions (e.g. buy notebooks → suggest pens or highlighters).

To support these decisions, we simulate a day of sales (`day1.csv`), process the transactions, mine **frequent itemsets** and **association rules**, and generate a small textual report summarizing the insights.

---

## 2. Project Structure

```text
stationery-market-basket/
│
├── dags/
│   └── apriori_pipeline_dag.py        # Airflow DAG definition
│
├── scripts/
│   ├── load_data.py                   # Helper utilities to load raw / cleaned data
│   ├── clean_data.py                  # Reads raw CSV and produces cleaned transactions
│   ├── apriori.py                     # Custom Apriori implementation (no mlxtend)
│   └── generate_report.py             # Builds a Markdown report from the Apriori results
│
├── data/
│   ├── raw/
│   │   └── day1.csv                   # Simulated sales for one day
│   └── processed/
│       └── cleaned_transactions.jsonl # Cleaned list of transactions
│
├── results/
│   ├── frequent_itemsets.csv          # Frequent itemsets discovered by Apriori
│   ├── association_rules.csv          # Association rules with metrics
│   └── summary_report.md              # Human-readable summary report
│
├── airflow_home/                      # Airflow metadata (usually not versioned)
├── architecture_diagram.png           # High-level pipeline diagram
├── README.md                          # This file
└── short_report.pdf                   # 2–4 page written report
```

---

## 3. Dataset Description

The dataset is a synthetic but realistic sample of sales for a stationery shop.

File: `data/raw/day1.csv`

Schema (example):

`transaction_id` – identifier of the transaction

`timestamp` – date and time of the purchase

`item` – product bought (e.g. "Notebook", "Blue Pen", "Eraser")

(optionally) `quantity`, `price`, `etc`.

Each row represents one item within a transaction.
The cleaning step groups rows by `transaction_id` to build a list of items per basket.

Example rows:

```text

transaction_id,timestamp,item
1,2025-01-01 10:02,Notebook
1,2025-01-01 10:02,Blue Pen
1,2025-01-01 10:02,Eraser
2,2025-01-01 10:05,Highlighter
2,2025-01-01 10:05,Notebook
...
```


The resulting cleaned `file data/processed/cleaned_transactions.jsonl` contains one JSON object per transaction with a list of items.

---

## 4. Environment Setup

### 4.1. Python and virtual environment
This project was developed and tested with **Python 3.10.**

```text
# From the project root
python3.10 -m venv venv
source venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt    # If available

# or explicitly (minimal set):
pip install apache-airflow==2.9.2 pandas
```
The Apriori implementation is custom; no external library such as mlxtend is used for the mining step.

### 4.2. Airflow configuration

From the project root:

```text
export AIRFLOW_HOME="$PWD/airflow_home"
```
Initialize the Airflow metadata database:
```text
airflow db init
```
Create an admin user:
```text
airflow users create \
    --username airflow \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@example.com \
    --password airflow
```
---

## 5. Running the Pipeline with Airflow

### 5.1. Start webserver and scheduler
In **Terminal 1:**
```text
cd /path/to/stationery-market-basket
source venv/bin/activate
export AIRFLOW_HOME="$PWD/airflow_home"

airflow webserver --port 8080
```
In **Terminal 2:**
```text
cd /path/to/stationery-market-basket
source venv/bin/activate
export AIRFLOW_HOME="$PWD/airflow_home"

airflow scheduler
```

### 5.2. Open the Airflow UI
Open your browser at:
```text
http://localhost:8080
```
Log in with the admin user (e.g. `airflow / airflow`).
Turn it on using the toggle, and then click Trigger DAG to run the full pipeline.
---

## 6. DAG Description
The DAG is defined in `dags/apriori_pipeline_dag.py` and has three main tasks:

1. `extract_and_clean`
   - **Type:** `PythonOperator`
   - **Script:** `scripts/clean_data.py`
   - **Input:** `data/raw/day1.csv`
   - **Output:** `data/processed/cleaned_transactions.jsonl`
   - **Logic:**
     - Reads the raw CSV.
     - Normalizes item names.
     - Groups by `transaction_id` to build a list of items per basket.
     - Stores the cleaned transactions as newline-delimited JSON.

2. `apriori_mining`
   - **Type:** `PythonOperator`
   - **Script:** `scripts/apriori.py`
   - **Input:** `data/processed/cleaned_transactions.jsonl`
   - **Outputs:**
     - `results/frequent_itemsets.csv`
     - `results/association_rules.csv`
   - **Logic:**
     - Runs a custom implementation of the Apriori algorithm.
     - Finds frequent itemsets above a minimum support threshold.
     - Generates association rules with minimum confidence.
     - Computes support, confidence and lift for each rule.

3. `generate_report`
   - **Type:** `PythonOperator`
   - **Script:** `scripts/generate_report.py`
   - **Inputs:**
     - `results/frequent_itemsets.csv`
     - `results/association_rules.csv`
   - **Output:** `results/summary_report.md`
   - **Logic:**
     - Selects the most relevant itemsets and rules (e.g. highest lift).
     - Produces a Markdown report summarizing the key findings for the shop owner.

The dependencies are:

```text
extract_and_clean  >>  apriori_mining  >>  generate_report
```

---

## 7. Custom Apriori Implementation
The file `scripts/apriori.py` implements Apriori from scratch without mlxtend.  
The high-level steps are:

1. **Build the initial candidate set**
   - From the cleaned transactions, count the support of all individual items.
   - Keep only those above `min_support` as the 1-item frequent set `L1`.

2. **Generate candidate k-itemsets**
   - For each `k ≥ 2`:
     - Join frequent (`k-1`)-itemsets to generate candidate k-itemsets (`Ck`).
     - Apply the Apriori pruning rule: if any (`k-1`)-subset of a candidate is not frequent, drop the candidate.

3. **Count support and filter**
   - Scan all transactions to count how often each candidate in `Ck` appears.
   - Keep only those with support ≥ `min_support` → these form `Lk`.
   - Stop when `Lk` becomes empty.

4. **Generate association rules**
   - For each frequent itemset `Lk` with `k ≥ 2`:
     - Enumerate all non-empty proper subsets `A ⊂ Lk`.
     - For each subset, define the rule `A → (Lk \ A)`.
     - Compute:
       - `support(A ∪ B)`
       - `confidence(A → B) = support(A ∪ B) / support(A)`
       - `lift(A → B) = confidence / support(B)`
     - Keep rules above `min_confidence`.

The outputs are saved in CSV format to be easily inspected and consumed by the reporting step.

---

## 8. Outputs and How to Interpret Them
After a successful DAG run, check the `results/` folder:

1. `frequent_itemsets.csv`
   - **Columns (example):**
     - `itemset` – items in the set (e.g. `{'Notebook','Blue Pen'}`)
     - `support` – fraction of transactions that contain all items in the set
   - **Interpretation:** itemsets with higher support are very common co-purchases.

2. `association_rules.csv`
   - **Columns (example):**
     - `antecedent` – left-hand side of the rule (A)
     - `consequent` – right-hand side of the rule (B)
     - `support` – support of `A ∪ B`
     - `confidence` – probability of B given A
     - `lift` – how many times more likely B is when A occurs, compared to random
   - **Interpretation:**
     - A rule with high confidence and `lift > 1` is interesting for cross-selling.
     - Example: `{"Notebook"} → {"Blue Pen"}` with high confidence suggests placing pens close to notebooks.

3. `summary_report.md`
   - A human-readable document summarizing:
     - top frequent itemsets,
     - top rules,
     - and short recommendations for the shop owner.

---

## 9. Limitations and Future Work
- The dataset covers only one simulated day of sales; more days would give more robust patterns.
- Thresholds for support and confidence are fixed; in a real project they should be tuned or validated.
- Currently everything runs on a single machine with SQLite and the `SequentialExecutor`, which is fine for a course project but not for production.
- Future improvements could include:
  - migrating to a more scalable database and executor,
  - adding daily ingestion of new sales data,
  - and building a dashboard to visualize rules and item co-occurrence.

---

## 10. How This Project Meets the Course Requirements
- Uses **Apache Airflow** to orchestrate an end-to-end data mining pipeline.
- Implements **Apriori from scratch** (no `mlxtend`), demonstrating understanding of the algorithm.
- Produces the required artifacts:
  - cleaned transaction dataset,
  - frequent itemsets,
  - association rules,
  - and a textual report.
- Applies data mining techniques to a realistic business scenario (stationery shop).

---
## Architecture Diagram

The following diagram summarizes the Airflow DAG workflow and the data flow from raw transactions to Apriori outputs and reporting.

![Architecture Diagram](architecture_diagram.png)
