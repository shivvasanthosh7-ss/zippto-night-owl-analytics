
"""
Zippto Night Owl - Advanced Experiment Analysis
Mandatory Requirement M4 + Bonus Analysis
Author: Shivva Santhosh
"""

from pathlib import Path
import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest

# ==========================================================
# 1. CONFIGURATION
# ==========================================================

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUT = ROOT / "outputs"

OUTPUT.mkdir(exist_ok=True)

RNG = np.random.default_rng(42)
BOOTSTRAPS = 2000
ALPHA = 0.05

orders = pd.read_parquet(
    PROCESSED / "orders_with_economics.parquet"
)

experiment = pd.read_csv(
    RAW / "experiment_assignment.csv"
)

customers = pd.read_csv(
    RAW / "customers.csv"
)

assert experiment["customer_id"].is_unique
assert customers["customer_id"].is_unique

assert set(experiment["experiment_group"]) == {
    "control", "free_delivery"
}

assert pd.to_datetime(
    experiment["assigned_at"]
).dt.normalize().eq(
    pd.Timestamp("2026-09-28")
).all()

users = experiment.merge(
    customers,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

post = orders.loc[orders["since_launch"]].copy()
pre = orders.loc[~orders["since_launch"]].copy()

night = post.loc[post["is_night"]].copy()
day = post.loc[~post["is_night"]].copy()

print("=" * 70)
print("ZIP PTO NIGHT OWL - EXPERIMENT ANALYSIS")
print("=" * 70)

# ==========================================================
# 2. RANDOMISATION CHECK
# ==========================================================

group_counts = experiment[
    "experiment_group"
].value_counts()

n_control = int(group_counts["control"])
n_treatment = int(group_counts["free_delivery"])

total_users = len(experiment)

chi2, srm_p = stats.chisquare(
    [n_control, n_treatment],
    f_exp=[total_users / 2, total_users / 2]
)

randomisation = pd.DataFrame([{
    "total_assigned": total_users,
    "control_users": n_control,
    "treatment_users": n_treatment,
    "expected_per_group": total_users / 2,
    "chi_square": chi2,
    "p_value": srm_p,
    "sample_ratio_mismatch": srm_p < ALPHA
}])

randomisation.to_csv(
    OUTPUT / "randomisation_check.csv",
    index=False
)

print("\nRANDOMISATION CHECK")
print(randomisation.to_string(index=False))

# ==========================================================
# 3. BUILD CUSTOMER-LEVEL METRICS
# ==========================================================

def attach_metrics(base, data, prefix):

    metrics = (
        data.groupby("customer_id")
        .agg(
            orders=("order_id", "size"),
            gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            variable_margin=("variable_margin", "sum"),
            full_margin=("contribution_margin", "sum"),
            delivery_fee=("delivery_fee", "sum")
        )
        .add_prefix(prefix + "_")
        .reset_index()
    )

    base = base.merge(
        metrics,
        on="customer_id",
        how="left",
        validate="one_to_one"
    )

    cols = [
        c for c in metrics.columns
        if c != "customer_id"
    ]

    base[cols] = base[cols].fillna(0)

    return base


users = attach_metrics(users, pre, "pre")
users = attach_metrics(users, post, "post")
users = attach_metrics(users, night, "night")
users = attach_metrics(users, day, "day")

users = attach_metrics(
    users,
    pre.loc[~pre["is_night"]],
    "pre_day"
)

users["night_conversion"] = (
    users["night_orders"] > 0
).astype(int)

users["night_repeat"] = (
    users["night_orders"] >= 2
).astype(int)

users["day_order_change"] = (
    users["day_orders"]
    - users["pre_day_orders"]
)

control = users.loc[
    users["experiment_group"].eq("control")
].copy()

treatment = users.loc[
    users["experiment_group"].eq("free_delivery")
].copy()

assert len(users) == total_users

assert (
    users["night_orders"].sum()
    == night["customer_id"].isin(
        experiment["customer_id"]
    ).sum()
)

# ==========================================================
# 4. BASELINE BALANCE
# ==========================================================

def smd(c, t):

    c = np.asarray(c, dtype=float)
    t = np.asarray(t, dtype=float)

    pooled_sd = np.sqrt(
        (c.var(ddof=1) + t.var(ddof=1)) / 2
    )

    if pooled_sd == 0:
        return 0 if t.mean() == c.mean() else np.inf

    return (t.mean() - c.mean()) / pooled_sd


balance_rows = []

baseline_metrics = [
    "pre_orders",
    "pre_gmv",
    "pre_net_gmv",
    "pre_variable_margin",
    "pre_day_orders"
]

for metric in baseline_metrics:

    c = control[metric]
    t = treatment[metric]

    balance_rows.append({
        "metric": metric,
        "control_mean": c.mean(),
        "treatment_mean": t.mean(),
        "standardised_mean_difference": smd(c, t)
    })

# Check customer city balance when available
if "city" in users.columns:

    for city in sorted(users["city"].dropna().unique()):

        c = control["city"].eq(city).astype(int)
        t = treatment["city"].eq(city).astype(int)

        balance_rows.append({
            "metric": f"city_{city}",
            "control_mean": c.mean(),
            "treatment_mean": t.mean(),
            "standardised_mean_difference": smd(c, t)
        })

balance = pd.DataFrame(balance_rows)

balance["potential_imbalance"] = (
    balance["standardised_mean_difference"]
    .abs().ge(0.1)
)

balance.to_csv(
    OUTPUT / "baseline_balance.csv",
    index=False
)

print("\nBASELINE BALANCE")
print(balance.round(4).to_string(index=False))

# ==========================================================
# 5. STATISTICAL TEST FUNCTIONS
# ==========================================================

def relative_lift(c, t):
    if abs(c) < 1e-12:
        return np.nan
    return 100 * (t - c) / abs(c)


def welch_effect(c, t):

    c = np.asarray(c, dtype=float)
    t = np.asarray(t, dtype=float)

    effect = t.mean() - c.mean()

    vc = c.var(ddof=1) / len(c)
    vt = t.var(ddof=1) / len(t)

    se = np.sqrt(vc + vt)

    if se == 0:
        return effect, effect, effect, (
            1.0 if effect == 0 else 0.0
        )

    df = (vc + vt)**2 / (
        vc**2 / (len(c) - 1)
        + vt**2 / (len(t) - 1)
    )

    critical = stats.t.ppf(0.975, df)

    p = stats.ttest_ind(
        t, c, equal_var=False
    ).pvalue

    return (
        effect,
        effect - critical * se,
        effect + critical * se,
        p
    )


def mean_result(label, metric, scale=1):

    c = control[metric].to_numpy() * scale
    t = treatment[metric].to_numpy() * scale

    effect, low, high, p = welch_effect(c, t)

    return {
        "metric": label,
        "control": c.mean(),
        "free_delivery": t.mean(),
        "absolute_effect": effect,
        "relative_lift_pct": relative_lift(
            c.mean(), t.mean()
        ),
        "ci_95_lower": low,
        "ci_95_upper": high,
        "p_value": p,
        "method": "Welch t-test, customer level"
    }


def ratio_result(label, numerator, denominator):

    c_num = control[numerator].to_numpy()
    c_den = control[denominator].to_numpy()

    t_num = treatment[numerator].to_numpy()
    t_den = treatment[denominator].to_numpy()

    c_ratio = c_num.sum() / c_den.sum()
    t_ratio = t_num.sum() / t_den.sum()

    effects = []

    # Resample customers, not individual orders.
    for _ in range(BOOTSTRAPS):

        ci = RNG.integers(
            0, len(c_num), len(c_num)
        )

        ti = RNG.integers(
            0, len(t_num), len(t_num)
        )

        cb = c_num[ci].sum() / c_den[ci].sum()
        tb = t_num[ti].sum() / t_den[ti].sum()

        effects.append(tb - cb)

    low, high = np.percentile(
        effects, [2.5, 97.5]
    )

    # Ratio-estimator influence functions
    # provide a customer-level significance test.
    c_if = (
        c_num - c_ratio * c_den
    ) / c_den.mean()

    t_if = (
        t_num - t_ratio * t_den
    ) / t_den.mean()

    se = np.sqrt(
        c_if.var(ddof=1) / len(c_if)
        + t_if.var(ddof=1) / len(t_if)
    )

    effect = t_ratio - c_ratio

    p = (
        2 * stats.norm.sf(abs(effect / se))
        if se > 0 else float(effect == 0)
    )

    return {
        "metric": label,
        "control": c_ratio,
        "free_delivery": t_ratio,
        "absolute_effect": effect,
        "relative_lift_pct": relative_lift(
            c_ratio, t_ratio
        ),
        "ci_95_lower": low,
        "ci_95_upper": high,
        "p_value": p,
        "method": "Customer bootstrap CI; ratio delta test"
    }

# ==========================================================
# 6. CONVERSION ANALYSIS
# ==========================================================

c_success = int(control["night_conversion"].sum())
t_success = int(treatment["night_conversion"].sum())

c_rate = c_success / n_control
t_rate = t_success / n_treatment

z_stat, conversion_p = proportions_ztest(
    [t_success, c_success],
    [n_treatment, n_control]
)

conversion_effect = t_rate - c_rate

conversion_se = np.sqrt(
    c_rate * (1 - c_rate) / n_control
    + t_rate * (1 - t_rate) / n_treatment
)

results = [{
    "metric": "Night conversion (%)",
    "control": c_rate * 100,
    "free_delivery": t_rate * 100,
    "absolute_effect": conversion_effect * 100,
    "relative_lift_pct": relative_lift(
        c_rate, t_rate
    ),
    "ci_95_lower": (
        conversion_effect - 1.96 * conversion_se
    ) * 100,
    "ci_95_upper": (
        conversion_effect + 1.96 * conversion_se
    ) * 100,
    "p_value": conversion_p,
    "method": "Two-proportion z-test"
}]

# ==========================================================
# 7. FREQUENCY, AOV AND PROFITABILITY
# ==========================================================

results.append(
    mean_result(
        "Night orders per assigned user",
        "night_orders"
    )
)

results.append(
    mean_result(
        "Night repeat conversion (%)",
        "night_repeat",
        scale=100
    )
)

results.append(
    ratio_result(
        "Night AOV (INR)",
        "night_gmv",
        "night_orders"
    )
)

results.append(
    ratio_result(
        "Night variable margin per order (INR)",
        "night_variable_margin",
        "night_orders"
    )
)

results.append(
    mean_result(
        "Night variable margin per assigned user (INR)",
        "night_variable_margin"
    )
)

results.append(
    mean_result(
        "Total variable margin per assigned user (INR)",
        "post_variable_margin"
    )
)

results.append(
    ratio_result(
        "Night fully loaded margin per order (INR)",
        "night_full_margin",
        "night_orders"
    )
)

results.append(
    mean_result(
        "Night delivery fees per assigned user (INR)",
        "night_delivery_fee"
    )
)

results_df = pd.DataFrame(results)

results_df["significant_at_5pct"] = (
    results_df["p_value"] < ALPHA
)

# Holm adjustment for multiple comparisons
from statsmodels.stats.multitest import multipletests

results_df["holm_adjusted_p"] = multipletests(
    results_df["p_value"],
    method="holm"
)[1]

results_df["significant_after_adjustment"] = (
    results_df["holm_adjusted_p"] < ALPHA
)

results_df.to_csv(
    OUTPUT / "experiment_results.csv",
    index=False
)

print("\nEXPERIMENT RESULTS")
print(
    results_df.drop(columns="method")
    .round(4).to_string(index=False)
)

# ==========================================================
# 8. WEEKLY NOVELTY EFFECT
# ==========================================================

weekly_rows = []
weekly_user_counts = {}

for week in range(9, 17):

    week_orders = night.loc[
        night["week"].eq(week)
    ]

    counts = week_orders.groupby(
        "customer_id"
    ).size()

    c = control["customer_id"].map(
        counts
    ).fillna(0).to_numpy()

    t = treatment["customer_id"].map(
        counts
    ).fillna(0).to_numpy()

    weekly_user_counts[week] = (c, t)

    effect, low, high, p = welch_effect(c, t)

    weekly_rows.append({
        "launch_week": week - 8,
        "control_orders_per_user": c.mean(),
        "treatment_orders_per_user": t.mean(),
        "absolute_effect": effect,
        "lift_pct": relative_lift(
            c.mean(), t.mean()
        ),
        "ci_95_lower": low,
        "ci_95_upper": high,
        "p_value": p
    })

weekly = pd.DataFrame(weekly_rows)

weekly["holm_adjusted_p"] = multipletests(
    weekly["p_value"],
    method="holm"
)[1]

weekly.to_csv(
    OUTPUT / "weekly_novelty_effect.csv",
    index=False
)

# Compare first four weeks with final four weeks
# using within-customer changes.

early_c = np.mean([
    weekly_user_counts[w][0]
    for w in range(9, 13)
], axis=0)

early_t = np.mean([
    weekly_user_counts[w][1]
    for w in range(9, 13)
], axis=0)

late_c = np.mean([
    weekly_user_counts[w][0]
    for w in range(13, 17)
], axis=0)

late_t = np.mean([
    weekly_user_counts[w][1]
    for w in range(13, 17)
], axis=0)

change, low, high, p = welch_effect(
    late_c - early_c,
    late_t - early_t
)

novelty = pd.DataFrame([{
    "early_effect": early_t.mean() - early_c.mean(),
    "late_effect": late_t.mean() - late_c.mean(),
    "change_in_treatment_effect": change,
    "ci_95_lower": low,
    "ci_95_upper": high,
    "p_value": p,
    "evidence_of_decay": change < 0 and p < ALPHA
}])

novelty.to_csv(
    OUTPUT / "novelty_decay_test.csv",
    index=False
)

print("\nWEEKLY NOVELTY EFFECT")
print(weekly.round(4).to_string(index=False))

print("\nNOVELTY DECAY TEST")
print(novelty.round(4).to_string(index=False))

# ==========================================================
# 9. BONUS: DAYTIME SPILLOVER
# ==========================================================

spillover = pd.DataFrame([
    mean_result(
        "Day orders per assigned user",
        "day_orders"
    ),
    mean_result(
        "Day orders pre-post change",
        "day_order_change"
    ),
    mean_result(
        "Day variable margin per assigned user",
        "day_variable_margin"
    )
])

spillover.to_csv(
    OUTPUT / "daytime_spillover.csv",
    index=False
)

# Observational comparison:
# night users versus customers without night orders.

users["night_user"] = np.where(
    users["night_orders"] > 0,
    "Night user",
    "Non-night user"
)

observational = (
    users.groupby("night_user")
    .agg(
        customers=("customer_id", "size"),
        pre_day_orders_per_user=(
            "pre_day_orders", "mean"
        ),
        post_day_orders_per_user=(
            "day_orders", "mean"
        ),
        day_order_change=(
            "day_order_change", "mean"
        )
    )
    .reset_index()
)

observational.to_csv(
    OUTPUT / "night_user_daytime_behaviour.csv",
    index=False
)

print("\nDAYTIME SPILLOVER")
print(spillover.round(4).to_string(index=False))

print("\nOBSERVATIONAL NIGHT USER COMPARISON")
print(observational.round(4).to_string(index=False))

# ==========================================================
# 10. INCREMENTAL BUSINESS IMPACT
# ==========================================================

frequency = results_df.loc[
    results_df["metric"].eq(
        "Night orders per assigned user"
    )
].iloc[0]

margin = results_df.loc[
    results_df["metric"].eq(
        "Night variable margin per assigned user (INR)"
    )
].iloc[0]

total_margin = results_df.loc[
    results_df["metric"].eq(
        "Total variable margin per assigned user (INR)"
    )
].iloc[0]

incremental_orders = (
    frequency["absolute_effect"] * n_treatment
)

incremental_night_margin = (
    margin["absolute_effect"] * n_treatment
)

incremental_total_margin = (
    total_margin["absolute_effect"] * n_treatment
)

impact = pd.DataFrame([{
    "treatment_users": n_treatment,
    "night_frequency_lift_pct":
        frequency["relative_lift_pct"],
    "estimated_incremental_night_orders":
        incremental_orders,
    "estimated_incremental_night_variable_margin":
        incremental_night_margin,
    "estimated_incremental_total_variable_margin":
        incremental_total_margin,
    "total_margin_ci_lower":
        total_margin["ci_95_lower"] * n_treatment,
    "total_margin_ci_upper":
        total_margin["ci_95_upper"] * n_treatment
}])

impact.to_csv(
    OUTPUT / "incremental_business_impact.csv",
    index=False
)

print("\nINCREMENTAL BUSINESS IMPACT")
print(impact.T.round(2).to_string(header=False))

# ==========================================================
# 11. VALIDATE AGAINST Q12
# ==========================================================

q12 = pd.read_csv(
    OUTPUT / "question_results" / "Q12.csv"
)

q12_lift = q12.loc[
    q12["experiment_group"].eq("free_delivery"),
    "lift_vs_control_pct"
].iloc[0]

assert np.isclose(
    frequency["relative_lift_pct"],
    q12_lift,
    atol=0.01
)

# ==========================================================
# 12. GENERATE EXPERIMENT REPORT
# ==========================================================

def markdown_table(df):

    columns = list(df.columns)

    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join(
            ["---"] * len(columns)
        ) + " |"
    ]

    for row in df.round(4).itertuples(
        index=False, name=None
    ):
        lines.append(
            "| " + " | ".join(map(str, row)) + " |"
        )

    return "\n".join(lines)


if srm_p < ALPHA:
    randomisation_text = (
        "Sample ratio mismatch detected. "
        "Investigate assignment before causal interpretation."
    )
else:
    randomisation_text = (
        "No statistically significant sample ratio mismatch. "
        "This does not prove perfect randomisation."
    )

if novelty.iloc[0]["evidence_of_decay"]:
    novelty_text = (
        "Evidence that the absolute frequency effect "
        "declined in the final four weeks."
    )
else:
    novelty_text = (
        "No statistically significant evidence of "
        "effect decay in the early-late comparison."
    )

if total_margin["ci_95_lower"] > 0:
    decision = (
        "Positive incremental variable contribution. "
        "Consider a targeted continuation test."
    )
elif total_margin["ci_95_upper"] < 0:
    decision = (
        "Negative incremental variable contribution. "
        "Do not expand blanket free delivery."
    )
else:
    decision = (
        "Profitability effect remains uncertain. "
        "Avoid blanket expansion pending further evidence."
    )

if srm_p < ALPHA:
    decision = (
        "Resolve the assignment integrity issue "
        "before making a causal rollout decision."
    )

report = [
    "# Zippto Night Owl - Experiment Readout",
    "",
    "**Author:** Shivva Santhosh",
    "",
    "## Executive Summary",
    "",
    f"- Assigned users: {total_users:,}",
    f"- Frequency lift: "
    f"{frequency['relative_lift_pct']:.2f}%",
    f"- Incremental night orders: "
    f"{incremental_orders:,.0f}",
    f"- Incremental total variable contribution: "
    f"INR {incremental_total_margin:,.2f}",
    "",
    "## Randomisation",
    "",
    randomisation_text,
    "",
    markdown_table(randomisation),
    "",
    "## Baseline Balance",
    "",
    markdown_table(balance),
    "",
    "## Treatment Effects",
    "",
    markdown_table(
        results_df.drop(columns="method")
    ),
    "",
    "## Weekly Novelty Effect",
    "",
    markdown_table(weekly),
    "",
    novelty_text,
    "",
    markdown_table(novelty),
    "",
    "## Daytime Spillover",
    "",
    markdown_table(spillover),
    "",
    "## Night User Behaviour",
    "",
    markdown_table(observational),
    "",
    "This comparison is observational, not causal.",
    "",
    "## Business Recommendation",
    "",
    decision,
    "",
    "## Methodology and Limitations",
    "",
    "- Intention-to-treat analysis includes all assigned users.",
    "- Frequency is measured per assigned customer.",
    "- Conversion means at least one delivered night order.",
    "- AOV is total GMV divided by total delivered orders.",
    "- Confidence intervals are at the customer level.",
    "- Ratio metrics use 2,000 bootstrap resamples.",
    "- Holm correction addresses multiple testing.",
    "- Shared fixed store costs are not incremental "
    "user-level costs.",
    "- Fully loaded margin uses allocated active-night costs.",
    "- AOV among realised orders may reflect customer selection.",
    "- Delivered-order data cannot measure checkout conversion.",
    "- Eight weeks cannot establish long-term habit formation.",
    "- Night user versus non-night user comparisons "
    "may contain selection bias.",
    "- Shared rider and store capacity may create "
    "interference between experiment groups.",
    ""
]

(
    OUTPUT / "experiment_summary.md"
).write_text(
    "\n".join(report),
    encoding="utf-8"
)

# Save customer-level data locally for further analysis
users.to_parquet(
    PROCESSED / "experiment_user_metrics.parquet",
    index=False
)

print("\nBUSINESS RECOMMENDATION")
print(decision)

print("\n" + "=" * 70)
print("ALL EXPERIMENT VALIDATION CHECKS PASSED")
print("EXPERIMENT ANALYSIS COMPLETED SUCCESSFULLY")
print("=" * 70)
