
"""
Zippto Night Owl - 12 Business Questions
Mandatory Requirement M3
Author: Shivva Santhosh
"""

from pathlib import Path
import pandas as pd
import duckdb
import json
import re
import math

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUT = ROOT / "outputs"
SQL = ROOT / "sql"

OUTPUT.mkdir(exist_ok=True)

# ==========================================================
# 1. LOAD ANALYTICAL DATA
# ==========================================================

orders = pd.read_parquet(
    PROCESSED / "orders_with_economics.parquet"
)

store_nights = pd.read_parquet(
    PROCESSED / "store_nights.parquet"
)

experiment = pd.read_csv(
    RAW / "experiment_assignment.csv"
)

cleaning_metrics = pd.read_csv(
    OUTPUT / "cleaning_metrics.csv"
)

# ==========================================================
# 2. VALIDATE INPUTS
# ==========================================================

assert orders["order_id"].is_unique

assert experiment["customer_id"].is_unique, (
    "Duplicate experiment assignments"
)

assert experiment["customer_id"].notna().all()

assert set(experiment["experiment_group"]) == {
    "control", "free_delivery"
}

post_night = orders.loc[
    orders["since_launch"] & orders["is_night"]
]

unassigned = post_night.loc[
    ~post_night["customer_id"].isin(
        experiment["customer_id"]
    )
]

print(
    "Night orders without experiment assignment:",
    len(unassigned)
)

# ==========================================================
# 3. REGISTER DUCKDB TABLES
# ==========================================================

con = duckdb.connect(database=":memory:")

con.register("orders", orders)
con.register("store_nights", store_nights)
con.register("experiment", experiment)
con.register("cleaning_metrics", cleaning_metrics)

# ==========================================================
# 4. BUSINESS QUESTION DEFINITIONS
# ==========================================================

questions = {
    1: "How many delivered orders are there after cleaning?",
    2: "Net GMV by city since launch, ranked.",
    3: "Share of night orders since launch.",
    4: "Average order value for night and day.",
    5: "On-time delivery percentage for night and day.",
    6: "Contribution margin per order for night and day.",
    7: "City with the most negative night margin.",
    8: "Night customer repeat rate.",
    9: "Refunded GMV as percentage of GMV.",
    10: "Number of duplicate order rows removed.",
    11: "Number of raw UTC timestamp rows.",
    12: "Experiment night orders per user and lift."
}

# ==========================================================
# 5. LOAD SQL QUERIES
# ==========================================================

sql_text = (
    SQL / "12_business_questions.sql"
).read_text(encoding="utf-8-sig")

# Split using numbered SQL question headings
parts = re.split(
    r"(?m)^-- Q(\d+):[^\n]*\n",
    sql_text
)

queries = {}

for i in range(1, len(parts), 2):
    question_id = int(parts[i])
    query = parts[i + 1].strip()
    queries[question_id] = query

assert set(queries) == set(range(1, 13)), (
    "SQL file must contain all 12 questions"
)

# ==========================================================
# 6. EXECUTE ALL QUESTIONS
# ==========================================================

answers = []
results = {}

answer_dir = OUTPUT / "question_results"
answer_dir.mkdir(exist_ok=True)

print("=" * 70)
print("ZIP PTO NIGHT OWL - BUSINESS QUESTIONS")
print("=" * 70)

for qid in range(1, 13):

    query = queries[qid]

    result = con.execute(query).df()

    results[qid] = result

    result.to_csv(
        answer_dir / f"Q{qid:02d}.csv",
        index=False
    )

    print(f"\nQ{qid}. {questions[qid]}")
    print("-" * 70)
    print(result.to_string(index=False))

    answers.append({
        "question_id": qid,
        "question": questions[qid],
        "answer": result.to_json(
            orient="records"
        ),
        "sql_query": query
    })

# ==========================================================
# 7. CROSS-VALIDATE ANSWERS
# ==========================================================

assert int(
    results[1]["delivered_orders"].iloc[0]
) == len(orders)

assert int(
    results[10]["duplicate_rows_removed"].iloc[0]
) == int(
    cleaning_metrics["duplicate_rows_removed"].iloc[0]
)

assert int(
    results[11]["raw_utc_rows"].iloc[0]
) == int(
    cleaning_metrics["raw_utc_rows"].iloc[0]
)

# Reconcile city GMV
assert math.isclose(
    results[2]["net_gmv"].sum(),
    orders.loc[
        orders["since_launch"], "net_gmv"
    ].sum(),
    abs_tol=0.05
)

# Validate experiment denominators
assert (
    results[12]["assigned_users"].sum()
    == len(experiment)
)

assert (
    results[12]["total_night_orders"].sum()
    + len(unassigned)
    == len(post_night)
)

# Cross-check contribution margin with Phase 3
profitability = pd.read_csv(
    OUTPUT / "day_night_profitability.csv"
)

for _, row in results[6].iterrows():

    expected = profitability.loc[
        profitability["hour_band"].eq(
            row["hour_band"]
        ),
        "margin_per_order"
    ].iloc[0]

    assert math.isclose(
        row["margin_per_order"],
        expected,
        abs_tol=0.01
    )

# ==========================================================
# 8. SAVE MASTER ANSWER TABLE
# ==========================================================

answer_df = pd.DataFrame(answers)

answer_df.to_csv(
    OUTPUT / "business_answers.csv",
    index=False
)

with open(
    OUTPUT / "business_answers.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        answers,
        file,
        indent=2,
        ensure_ascii=False
    )

# ==========================================================
# 9. GENERATE MARKDOWN REPORT
# ==========================================================

def markdown_table(df):

    headers = [str(c) for c in df.columns]

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(
            ["---"] * len(headers)
        ) + " |"
    ]

    for row in df.itertuples(
        index=False, name=None
    ):
        values = [str(v) for v in row]

        lines.append(
            "| " + " | ".join(values) + " |"
        )

    return "\n".join(lines)

report = [
    "# Zippto Night Owl",
    "## The 12 Business Questions",
    "",
    "**Author:** Shivva Santhosh",
    "",
    "**SQL Engine:** DuckDB",
    "",
    "**Scope:** Cleaned delivered orders.",
    "",
    "**Launch:** 28 September 2026, 00:00 IST.",
    "",
    "**Night:** 00:00 to 04:00 IST.",
    "",
    "## Summary Answer Table",
    "",
    "| Question | Business question | Answer | SQL |",
    "|---|---|---|---|"
]

for qid in range(1, 13):

    result = results[qid]

    answer_text = "<br>".join(
        "; ".join(
            f"{column}: {value}"
            for column, value in row.items()
        )
        for row in result.to_dict("records")
    )

    report.append(
        f"| Q{qid} | {questions[qid]} | "
        f"{answer_text} | [Query](#q{qid}) |"
    )

for qid in range(1, 13):

    report.extend([
        "",
        f"## Q{qid}",
        "",
        questions[qid],
        "",
        "### Answer",
        "",
        markdown_table(results[qid]),
        "",
        "### SQL Query",
        "",
        "```sql",
        queries[qid],
        "```",
        ""
    ])

report.extend([
    "## Validation",
    "",
    "All automated answer checks passed.",
    "",
    "Night orders without experiment assignment: "
    + str(len(unassigned)),
    "",
    "Experiment lift uses all assigned users, "
    "including those with zero night orders.",
    "",
    "Contribution margin includes scheduled "
    "store-nights with zero orders."
])

(
    OUTPUT / "business_answers.md"
).write_text(
    "\n".join(report),
    encoding="utf-8"
)

con.close()

# ==========================================================
# 10. FINAL STATUS
# ==========================================================

print("\n" + "=" * 70)
print("ALL 12 BUSINESS QUESTIONS COMPLETED")
print("ALL ANSWER VALIDATION CHECKS PASSED")
print("=" * 70)

print("\nGenerated files:")
print("outputs/business_answers.csv")
print("outputs/business_answers.json")
print("outputs/business_answers.md")
print("outputs/question_results/Q01.csv to Q12.csv")