
"""
Zippto Night Owl | Intelligence Hub
Author: Shivva Santhosh
Executive Analytics and Decision Support Dashboard
"""

from pathlib import Path
import pandas as pd
import numpy as np
import streamlit as st
from src.ai_assistant import render_ai_assistant
import plotly.express as px
import plotly.graph_objects as go

# =========================================================
# 1. CONFIGURATION
# =========================================================

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "outputs"

st.set_page_config(
    page_title="Zippto Night Owl | Intelligence Hub",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

COLORS = {
    "Day": "#38BDF8",
    "Night": "#A78BFA",
    "control": "#38BDF8",
    "free_delivery": "#A78BFA"
}

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}
[data-testid="stMetric"] {
    background: #172033;
    border: 1px solid #29354B;
    border-radius: 14px;
    padding: 18px;
}
[data-testid="stMetricValue"] {
    font-size: 28px;
    font-weight: 700;
}
[data-testid="stSidebar"] {
    background: #101827;
}
.hero {
    background: linear-gradient(
        120deg, #172033, #292052
    );
    border: 1px solid #37345E;
    border-radius: 18px;
    padding: 28px;
    margin-bottom: 24px;
}
.hero h1 {
    color: #F8FAFC;
    font-size: 34px;
    margin: 0;
}
.hero p {
    color: #CBD5E1;
    margin-top: 8px;
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# 2. LOAD DATA
# =========================================================

@st.cache_data
def load_data():

    orders = pd.read_parquet(
        DATA / "orders_with_economics.parquet"
    )

    assignment_path = (
        RAW / "experiment_assignment.csv"
    )

    if not assignment_path.exists():
        assignment_path = (
            DATA / "experiment_assignment.csv"
        )

    assignment = pd.read_csv(
        assignment_path
    )

    assignment = assignment[
        ["customer_id", "experiment_group"]
    ]

    assert assignment["customer_id"].is_unique

    orders = orders.merge(
        assignment,
        on="customer_id",
        how="left",
        validate="many_to_one"
    )

    orders["experiment_group"] = (
        orders["experiment_group"]
        .fillna("unassigned")
    )

    orders["order_date"] = pd.to_datetime(
        orders["order_date"]
    ).dt.normalize()

    nights = pd.read_parquet(
        DATA / "store_nights.parquet"
    )

    nights["order_date"] = pd.to_datetime(
        nights["order_date"]
    ).dt.normalize()

    nights["week"] = (
        (
            nights["order_date"]
            - pd.Timestamp("2026-08-03")
        ).dt.days // 7 + 1
    )

    return orders, nights


@st.cache_data
def read_output(filename):

    return pd.read_csv(
        OUTPUT / filename
    )


try:
    orders, store_nights = load_data()

except Exception as error:

    st.error(f"Unable to load project data: {error}")
    st.stop()


post = orders.loc[
    orders["since_launch"]
].copy()

# =========================================================
# 3. HELPER FUNCTIONS
# =========================================================

def money(value):

    if pd.isna(value):
        return "N/A"

    sign = "-" if value < 0 else ""
    value = abs(value)

    if value >= 10000000:
        return f"{sign}₹{value / 10000000:.2f} Cr"

    if value >= 100000:
        return f"{sign}₹{value / 100000:.2f} L"

    return f"{sign}₹{value:,.2f}"


def ratio(numerator, denominator):

    return (
        numerator / denominator
        if denominator else np.nan
    )


def pct(value):

    return (
        f"{value:.2f}%"
        if pd.notna(value) else "N/A"
    )


def chart(fig):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"),
        margin=dict(l=15, r=15, t=45, b=15),
        legend_title_text=""
    )

    st.plotly_chart(
        fig,
        use_container_width="stretch"
    )


def show_table(df):

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


def download_table(df, filename):

    st.download_button(
        "Download CSV",
        data=df.to_csv(index=False),
        file_name=filename,
        mime="text/csv",
        key=filename
    )


# =========================================================
# 4. SIDEBAR NAVIGATION AND FILTERS
# =========================================================

st.sidebar.title("🌙 ZIP PTO".replace(" ", ""))
st.sidebar.caption("NIGHT OWL INTELLIGENCE HUB")

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Unit Economics",
        "City Intelligence",
        "Experiment Lab",
        "Demand Forecast",
        "Data Quality",
        "AI Business Copilot",
        "Business Questions"
    ]
)

st.sidebar.divider()
st.sidebar.subheader("Operational Filters")

city_options = sorted(
    post["city"].unique()
)

cities = st.sidebar.multiselect(
    "City",
    city_options,
    default=city_options
)

bands = st.sidebar.multiselect(
    "Hour band",
    ["Day", "Night"],
    default=["Day", "Night"]
)

week_options = sorted(
    post["week"].unique().tolist()
)

weeks = st.sidebar.multiselect(
    "Dataset week",
    week_options,
    default=week_options
)

group_options = sorted(
    post["experiment_group"].unique()
)

groups = st.sidebar.multiselect(
    "Experiment group",
    group_options,
    default=group_options
)

st.sidebar.divider()
st.sidebar.caption(
    "Night: 00:00–04:00 IST"
)
st.sidebar.caption(
    "Launch: 28 September 2026"
)
st.sidebar.caption(
    "Delivered orders only"
)
st.sidebar.caption(
    "Developed by Shivva Santhosh"
)

filtered = post.loc[
    post["city"].isin(cities)
    & post["hour_band"].isin(bands)
    & post["week"].isin(weeks)
    & post["experiment_group"].isin(groups)
].copy()

# =========================================================
# 5. FIXED STORE COST ACCOUNTING
# =========================================================

# Non-idle store costs are already allocated
# to orders in the economics pipeline.
# Zero-order store nights have no order rows,
# so their costs must be added separately.

idle = store_nights.loc[
    store_nights["zero_order_night"].astype(bool)
    & store_nights["city"].isin(cities)
    & store_nights["week"].isin(weeks)
].copy()

if "Night" not in bands:
    idle = idle.iloc[0:0]

# Experiment groups do not own fixed store costs.
# When group-filtered, display variable contribution
# instead of making an arbitrary fixed-cost allocation.

group_filtered = (
    set(groups) != set(group_options)
)

margin_column = (
    "variable_margin"
    if group_filtered
    else "contribution_margin"
)

margin_label = (
    "Variable contribution"
    if group_filtered
    else "Contribution margin"
)

idle_cost = (
    0.0 if group_filtered
    else idle["fixed_night_cost"].sum()
)

total_margin = (
    filtered[margin_column].sum()
    - idle_cost
)

order_count = len(filtered)

net_gmv = filtered["net_gmv"].sum()

aov = (
    filtered["gmv"].mean()
)

margin_per_order = ratio(
    total_margin,
    order_count
)

on_time = (
    filtered["on_time"].mean() * 100
)

night_filtered = filtered.loc[
    filtered["is_night"]
]

night_customer_counts = (
    night_filtered.groupby("customer_id")
    .size()
)

repeat_rate = (
    night_customer_counts.ge(2).mean() * 100
    if len(night_customer_counts)
    else np.nan
)

operational_pages = [
    "Executive Overview",
    "Unit Economics",
    "City Intelligence"
]

if page in operational_pages:

    if group_filtered:
        st.info(
            "Experiment group filtering is active. "
            "Margins show variable contribution "
            "before fixed night store costs. "
            "Fixed costs are shared across groups."
        )

    if filtered.empty:
        st.warning(
            "No orders match the selected filters. "
            "Any applicable idle store costs are "
            "still included in total contribution."
        )


def margin_summary(group_columns):

    result = (
        filtered.groupby(
            group_columns,
            as_index=False
        )
        .agg(
            orders=("order_id", "size"),
            gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            margin=(margin_column, "sum")
        )
    )

    if not group_filtered and len(idle):

        idle_summary = idle.copy()
        idle_summary["hour_band"] = "Night"

        if all(
            col in idle_summary.columns
            for col in group_columns
        ):

            idle_summary = (
                idle_summary.groupby(
                    group_columns,
                    as_index=False
                )["fixed_night_cost"].sum()
            )

            result = result.merge(
                idle_summary,
                on=group_columns,
                how="outer"
            )

            numeric = [
                "orders", "gmv", "net_gmv",
                "net_revenue", "margin",
                "fixed_night_cost"
            ]

            result[numeric] = (
                result[numeric].fillna(0)
            )

            result["margin"] -= (
                result["fixed_night_cost"]
            )

    result["margin_per_order"] = (
        result["margin"]
        / result["orders"].replace(0, np.nan)
    )

    return result


# =========================================================
# 6. EXECUTIVE OVERVIEW
# =========================================================

if page == "Executive Overview":

    st.markdown("""
    <div class="hero">
        <h1>🌙 Night Owl Intelligence Hub</h1>
        <p>Demand • Profitability • Customer Behaviour
        • Experiment Intelligence</p>
    </div>
    """, unsafe_allow_html=True)

    a, b, c = st.columns(3)

    a.metric(
        "Delivered Orders",
        f"{order_count:,}"
    )

    b.metric(
        "Net GMV",
        money(net_gmv)
    )

    c.metric(
        "Average Order Value",
        money(aov)
    )

    d, e, f = st.columns(3)

    d.metric(
        f"{margin_label} / Order",
        money(margin_per_order)
    )

    e.metric(
        "Night Repeat Rate",
        pct(repeat_rate)
    )

    f.metric(
        "On-time Delivery",
        pct(on_time)
    )

    st.caption(
        "Repeat rate is the share of customers "
        "with at least two night orders within "
        "the selected filters."
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("Day vs Night Economics")

        summary = margin_summary(
            ["hour_band"]
        )

        fig = px.bar(
            summary,
            x="hour_band",
            y="margin_per_order",
            color="hour_band",
            color_discrete_map=COLORS,
            text_auto=".2f",
            labels={
                "margin_per_order":
                    "Margin per order (₹)",
                "hour_band": "Hour band"
            }
        )

        fig.add_hline(
            y=0,
            line_dash="dash"
        )

        chart(fig)

    with right:

        st.subheader("Weekly Demand")

        trend = (
            filtered.groupby(
                ["week", "hour_band"],
                as_index=False
            ).size()
            .rename(columns={"size": "orders"})
        )

        fig = px.line(
            trend,
            x="week",
            y="orders",
            color="hour_band",
            markers=True,
            color_discrete_map=COLORS
        )

        chart(fig)

    st.subheader("City Performance")

    city_summary = margin_summary(
        ["city", "hour_band"]
    )

    fig = px.bar(
        city_summary,
        x="city",
        y="margin_per_order",
        color="hour_band",
        barmode="group",
        color_discrete_map=COLORS,
        text_auto=".2f"
    )

    fig.add_hline(
        y=0,
        line_dash="dash"
    )

    chart(fig)

    st.subheader("Financial Snapshot")

    a, b, c = st.columns(3)

    a.metric(
        "Gross GMV",
        money(filtered["gmv"].sum())
    )

    b.metric(
        "Refund Amount",
        money(filtered["refund_amount"].sum())
    )

    c.metric(
        f"Total {margin_label}",
        money(total_margin)
    )

    show_table(city_summary.round(2))

    download_table(
        city_summary,
        "filtered_city_performance.csv"
    )

# =========================================================
# 7. UNIT ECONOMICS
# =========================================================

elif page == "Unit Economics":

    st.title("💰 Profitability Intelligence")

    st.caption(
        "From merchandise revenue to "
        "operating contribution."
    )

    revenue = filtered["net_revenue"].sum()

    rider = (
        filtered["rider_cost_per_order"].sum()
    )

    packaging = (
        filtered["packaging_cost"].sum()
    )

    fixed = (
        0.0 if group_filtered
        else filtered["allocated_night_cost"].sum()
        + idle_cost
    )

    a, b, c, d = st.columns(4)

    a.metric("Net Revenue", money(revenue))
    b.metric("Rider Cost", money(rider))
    c.metric("Packaging Cost", money(packaging))
    d.metric(
        "Store Cost",
        "Excluded" if group_filtered else money(fixed)
    )

    st.subheader("Contribution Margin Waterfall")

    fig = go.Figure(
        go.Waterfall(
            measure=[
                "absolute",
                "relative",
                "relative",
                "relative",
                "total"
            ],
            x=[
                "Net revenue",
                "Rider costs",
                "Packaging",
                "Store costs",
                margin_label
            ],
            y=[
                revenue,
                -rider,
                -packaging,
                -fixed,
                0
            ],
            connector={
                "line": {"color": "#64748B"}
            },
            decreasing={
                "marker": {"color": "#FB7185"}
            },
            increasing={
                "marker": {"color": "#34D399"}
            },
            totals={
                "marker": {"color": "#818CF8"}
            }
        )
    )

    fig.update_layout(
        yaxis_title="INR"
    )

    chart(fig)

    st.metric(
        "Final Contribution",
        money(total_margin)
    )

    st.subheader("Hourly Profitability")

    # Hourly chart uses the validated order-level
    # allocations. Idle store-night costs are shown
    # separately because they have no order hour.

    hourly = (
        filtered.groupby(
            ["hour", "city"],
            as_index=False
        )
        .agg(
            orders=("order_id", "size"),
            margin=(margin_column, "sum")
        )
    )

    hourly["margin_per_order"] = (
        hourly["margin"]
        / hourly["orders"]
    )

    fig = px.line(
        hourly,
        x="hour",
        y="margin_per_order",
        color="city",
        markers=True
    )

    fig.add_hline(
        y=0,
        line_dash="dash"
    )

    fig.update_xaxes(
        dtick=1,
        title="Hour of day (IST)"
    )

    chart(fig)

    st.caption(
        "Hourly chart excludes unallocated "
        "zero-order store-night costs. These "
        "are included in the total contribution."
    )

    st.metric(
        "Idle Store-night Cost Included",
        money(idle_cost)
    )

    st.subheader("City and Hour Band Economics")

    summary = margin_summary(
        ["city", "hour_band"]
    )

    show_table(summary.round(2))

    download_table(
        summary,
        "filtered_unit_economics.csv"
    )

    with st.expander("Margin methodology"):

        st.markdown("""
        **Cost sheet assumptions**

        - Merchandise gross margin: 22%.
        - Packaging: ₹7 per delivered order.
        - Night store cost: ₹2,300 per enabled
          store per night.
        - Rider cost: determined by order hour.
        - Refund treatment follows the validated
          economics pipeline.

        **Contribution margin**

        Net revenue minus rider costs,
        packaging costs and applicable
        night store costs.

        Zero-order store nights are retained
        in total financial calculations.
        """)

# =========================================================
# 8. CITY INTELLIGENCE
# =========================================================

elif page == "City Intelligence":

    st.title("🏙️ City & Store Intelligence")

    summary = margin_summary(
        ["city", "hour_band"]
    )

    night_summary = summary.loc[
        summary["hour_band"].eq("Night")
    ].sort_values("margin_per_order")

    st.subheader("Night Profitability Ranking")

    fig = px.bar(
        night_summary,
        x="margin_per_order",
        y="city",
        orientation="h",
        color="margin_per_order",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
        text_auto=".2f"
    )

    chart(fig)

    st.subheader("City × Hour Demand Heatmap")

    heatmap = (
        filtered.groupby(
            ["city", "hour"]
        ).size().unstack(fill_value=0)
        .reindex(columns=range(24), fill_value=0)
    )

    if not heatmap.empty:

        fig = px.imshow(
            heatmap,
            aspect="auto",
            color_continuous_scale="Purples",
            labels={
                "x": "Hour (IST)",
                "y": "City",
                "color": "Orders"
            }
        )

        chart(fig)

    st.subheader("Store-level Drill-down")

    if cities:

        selected_city = st.selectbox(
            "Select city for drill-down",
            cities
        )

        city_orders = filtered.loc[
            filtered["city"].eq(selected_city)
        ]

        city_idle = idle.loc[
            idle["city"].eq(selected_city)
        ]

        stores = (
            city_orders.groupby(
                "store_id",
                as_index=False
            )
            .agg(
                orders=("order_id", "size"),
                net_gmv=("net_gmv", "sum"),
                margin=(margin_column, "sum"),
                on_time_pct=("on_time", "mean")
            )
        )

        if not group_filtered:

            extra = (
                city_idle.groupby(
                    "store_id",
                    as_index=False
                )["fixed_night_cost"].sum()
            )

            stores = stores.merge(
                extra,
                on="store_id",
                how="outer"
            )

            for col in [
                "orders", "net_gmv",
                "margin", "fixed_night_cost"
            ]:
                stores[col] = (
                    stores[col].fillna(0)
                )

            stores["margin"] -= (
                stores["fixed_night_cost"]
            )

        stores["on_time_pct"] *= 100

        stores["margin_per_order"] = (
            stores["margin"]
            / stores["orders"].replace(0, np.nan)
        )

        stores = stores.sort_values(
            "margin"
        )

        show_table(stores.round(2))

        download_table(
            stores,
            "store_drilldown.csv"
        )

# =========================================================
# 9. EXPERIMENT LAB
# =========================================================

elif page == "Experiment Lab":

    st.title("🧪 Experiment Intelligence")

    st.info(
        "This page uses the complete assigned-user "
        "experiment population. Operational sidebar "
        "filters do not alter the statistical results."
    )

    results = read_output(
        "experiment_results.csv"
    )

    randomisation = read_output(
        "randomisation_check.csv"
    )

    impact = read_output(
        "incremental_business_impact.csv"
    ).iloc[0]

    a, b, c = st.columns(3)

    a.metric(
        "Night Frequency Lift",
        pct(impact["night_frequency_lift_pct"])
    )

    b.metric(
        "Incremental Night Orders",
        f"{impact['estimated_incremental_night_orders']:,.0f}"
    )

    c.metric(
        "Incremental Variable Contribution",
        money(
            impact[
                "estimated_incremental_total_variable_margin"
            ]
        )
    )

    st.subheader("Randomisation Integrity")

    show_table(randomisation.round(4))

    st.subheader("Baseline Balance")

    balance = read_output(
        "baseline_balance.csv"
    )

    fig = px.bar(
        balance,
        x="standardised_mean_difference",
        y="metric",
        orientation="h",
        color_discrete_sequence=["#818CF8"]
    )

    fig.add_vline(
        x=0.1,
        line_dash="dash",
        line_color="#F59E0B"
    )

    fig.add_vline(
        x=-0.1,
        line_dash="dash",
        line_color="#F59E0B"
    )

    chart(fig)

    show_table(balance.round(4))

    st.subheader("Treatment Effects")

    show_table(results.round(5))

    metric = st.selectbox(
        "Explore experiment metric",
        results["metric"].unique()
    )

    selected = results.loc[
        results["metric"].eq(metric)
    ].iloc[0]

    left, right = st.columns(2)

    with left:

        comparison = pd.DataFrame({
            "group": [
                "control", "free_delivery"
            ],
            "value": [
                selected["control"],
                selected["free_delivery"]
            ]
        })

        fig = px.bar(
            comparison,
            x="group",
            y="value",
            color="group",
            color_discrete_map=COLORS,
            text_auto=".3f"
        )

        chart(fig)

    with right:

        effect = selected["absolute_effect"]

        lower = selected["ci_95_lower"]
        upper = selected["ci_95_upper"]

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=[effect],
                y=[metric],
                mode="markers",
                marker={
                    "size": 14,
                    "color": "#A78BFA"
                },
                error_x={
                    "type": "data",
                    "symmetric": False,
                    "array": [
                        max(0, upper - effect)
                    ],
                    "arrayminus": [
                        max(0, effect - lower)
                    ]
                }
            )
        )

        fig.add_vline(
            x=0,
            line_dash="dash"
        )

        fig.update_layout(
            title="Effect with 95% confidence interval"
        )

        chart(fig)

    a, b, c = st.columns(3)

    a.metric(
        "Relative Lift",
        pct(selected["relative_lift_pct"])
    )

    b.metric(
        "P-value",
        f"{selected['p_value']:.5f}"
    )

    c.metric(
        "Holm-adjusted P-value",
        f"{selected['holm_adjusted_p']:.5f}"
    )

    st.caption(
        "The displayed confidence interval is "
        "the original metric-level interval, "
        "not a multiplicity-adjusted interval."
    )

    st.subheader("Novelty Effect Across Weeks")

    novelty = read_output(
        "weekly_novelty_effect.csv"
    )

    fig = px.line(
        novelty,
        x="launch_week",
        y=[
            "control_orders_per_user",
            "treatment_orders_per_user"
        ],
        markers=True
    )

    chart(fig)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=novelty["launch_week"],
            y=novelty["absolute_effect"],
            mode="lines+markers",
            error_y={
                "type": "data",
                "symmetric": False,
                "array": (
                    novelty["ci_95_upper"]
                    - novelty["absolute_effect"]
                ).clip(lower=0),
                "arrayminus": (
                    novelty["absolute_effect"]
                    - novelty["ci_95_lower"]
                ).clip(lower=0)
            },
            line={"color": "#A78BFA"}
        )
    )

    fig.add_hline(
        y=0,
        line_dash="dash"
    )

    fig.update_layout(
        title="Weekly treatment effect and uncertainty",
        xaxis_title="Launch week",
        yaxis_title="Incremental orders per user"
    )

    chart(fig)

    show_table(
        read_output("novelty_decay_test.csv")
        .round(5)
    )

    st.subheader("Bonus: Daytime Spillover")

    show_table(
        read_output("daytime_spillover.csv")
        .round(5)
    )

    st.subheader("Night-user Daytime Behaviour")

    show_table(
        read_output(
            "night_user_daytime_behaviour.csv"
        ).round(4)
    )

    st.caption(
        "Night-user comparisons are descriptive. "
        "They are not causal because night users "
        "may differ systematically from other users."
    )

    st.subheader("Business Impact")

    show_table(
        impact.to_frame().T.round(2)
    )

    download_table(
        results,
        "experiment_results.csv"
    )

# =========================================================
# 10. DEMAND FORECAST
# =========================================================

elif page == "Demand Forecast":

    st.title("📈 Predictive Intelligence")

    st.info(
        "Forecasts use the complete historical "
        "post-launch period. Select a city below "
        "to explore its forecast."
    )

    historical = read_output(
        "daily_night_demand.csv"
    )

    forecast = read_output(
        "night_demand_forecast.csv"
    )

    summary = read_output(
        "forecast_business_summary.csv"
    )

    selected_city = st.selectbox(
        "Forecast geography",
        ["Overall"] + city_options
    )

    selected = summary.loc[
        summary["city"].eq(selected_city)
    ].iloc[0]

    a, b, c = st.columns(3)

    a.metric(
        "Previous 28 Days",
        f"{selected['last_28_days_orders']:,.0f}"
    )

    b.metric(
        "Forecast Next 28 Days",
        f"{selected['next_28_days_forecast']:,.0f}",
        delta=pct(
            selected["forecast_change_pct"]
        )
    )

    c.metric(
        "Predicted Daily Average",
        f"{selected['forecast_daily_average']:,.0f}"
    )

    future = forecast.loc[
        forecast["city"].eq(selected_city)
    ].copy()

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=historical["date"],
            y=historical[selected_city],
            mode="lines",
            name="Historical demand",
            line={"color": "#38BDF8"}
        )
    )

    if future["lower_95_approx"].notna().all():

        fig.add_trace(
            go.Scatter(
                x=future["date"],
                y=future["upper_95_approx"],
                mode="lines",
                line={"width": 0},
                showlegend=False
            )
        )

        fig.add_trace(
            go.Scatter(
                x=future["date"],
                y=future["lower_95_approx"],
                mode="lines",
                fill="tonexty",
                fillcolor="rgba(52,211,153,0.15)",
                line={"width": 0},
                name="Approximate uncertainty"
            )
        )

    fig.add_trace(
        go.Scatter(
            x=future["date"],
            y=future["predicted_orders"],
            mode="lines",
            name="Forecast demand",
            line={
                "color": "#34D399",
                "dash": "dash"
            }
        )
    )

    fig.update_layout(
        yaxis_title="Night orders",
        xaxis_title="Date"
    )

    chart(fig)

    st.subheader("Four-week Forecast by City")

    weekly = read_output(
        "weekly_demand_forecast.csv"
    )

    fig = px.bar(
        weekly.loc[
            weekly["city"].ne("Overall")
        ],
        x="forecast_week",
        y="predicted_orders",
        color="city",
        barmode="group"
    )

    chart(fig)

    st.subheader("Model Accuracy Comparison")

    models = read_output(
        "forecast_model_comparison.csv"
    )

    fig = px.bar(
        models.loc[
            models["city"].eq(selected_city)
        ],
        x="model",
        y="wape_pct",
        color="model",
        text_auto=".2f"
    )

    chart(fig)

    show_table(
        read_output(
            "selected_forecast_models.csv"
        ).round(3)
    )

    st.subheader("Business Forecast Summary")

    show_table(summary.round(2))

    download_table(
        forecast,
        "night_demand_forecast.csv"
    )

    with st.expander("Forecast limitations"):

        st.markdown("""
        - Only 56 days of historical observations.
        - Rolling-origin backtesting.
        - Model selection and evaluation use
          the same backtests.
        - City uncertainty bands are approximate.
        - Overall forecast is the sum of
          city forecasts.
        - Overall model accuracy displayed above
          refers to independently fitted models,
          not the reconciled city forecast.
        - No calibrated overall prediction interval.
        - Holiday effects and future policy
          changes are not explicitly modelled.
        - Forecast period: 23 November to
          20 December 2026.
        """)

# =========================================================
# 11. DATA QUALITY
# =========================================================

elif page == "Data Quality":

    st.title("🛡️ Data Quality Centre")

    st.caption(
        "Full dataset audit across all 16 weeks. "
        "Operational filters do not apply."
    )

    metrics = read_output(
        "cleaning_metrics.csv"
    ).iloc[0]

    a, b, c, d = st.columns(4)

    a.metric(
        "Raw Rows",
        f"{metrics['raw_rows']:,.0f}"
    )

    b.metric(
        "Clean Delivered Orders",
        f"{metrics['cleaned_delivered_orders']:,.0f}"
    )

    c.metric(
        "Duplicates Removed",
        f"{metrics['duplicate_rows_removed']:,.0f}"
    )

    d.metric(
        "Raw UTC Rows",
        f"{metrics['raw_utc_rows']:,.0f}"
    )

    audit = read_output(
        "data_quality_audit.csv"
    )

    st.subheader("Data Cleaning Audit")

    show_table(audit)

    fig = px.bar(
        audit.loc[
            audit["rows_affected"].gt(0)
        ],
        x="rows_affected",
        y="issue",
        orientation="h",
        color_discrete_sequence=["#818CF8"]
    )

    chart(fig)

    st.caption(
        "Issue counts may overlap. They should "
        "not be summed as total removed rows."
    )

    st.subheader("Dataset Inventory")

    show_table(
        read_output("initial_data_audit.csv")
    )

    st.subheader("Live Validation Checks")

    checks = {
        "Unique delivered order IDs":
            orders["order_id"].is_unique,
        "No test orders":
            not orders["is_test"].any(),
        "Delivered orders only":
            orders["status"].eq("DELIVERED").all(),
        "Valid IST timestamps":
            orders["created_at_ist"].notna().all(),
        "Four standardised cities":
            orders["city"].nunique() == 4,
        "Non-negative GMV":
            orders["gmv"].ge(0).all(),
        "Clean order count reconciles":
            len(orders)
            == metrics["cleaned_delivered_orders"],
        "No unmatched refund IDs":
            metrics["unmatched_refund_ids"] == 0
    }

    for name, passed in checks.items():

        if passed:
            st.success(f"PASS — {name}")
        else:
            st.error(f"FAIL — {name}")

    download_table(
        audit,
        "data_quality_audit.csv"
    )

# =========================================================
# 12. BUSINESS QUESTIONS
# =========================================================

elif page == "AI Business Copilot":
    render_ai_assistant()

elif page == "Business Questions":

    st.title("🗄️ SQL Business Intelligence")

    st.caption(
        "Official 12 business questions with "
        "full-dataset answers and reproducible SQL. "
        "Operational filters do not apply."
    )

    answers = read_output(
        "business_answers.csv"
    )

    st.metric(
        "Business Questions Answered",
        f"{len(answers)} / 12"
    )

    for _, row in answers.iterrows():

        with st.expander(
            f"{row['question_id']} — {row['question']}"
        ):

            st.markdown("**Business Answer**")

            st.write(row["answer"])

            st.markdown("**SQL Query**")

            st.code(
                row["sql_query"],
                language="sql"
            )

    download_table(
        answers,
        "business_answers.csv"
    )

# =========================================================
# 13. FOOTER
# =========================================================

st.divider()

st.caption(
    "Zippto Night Owl Intelligence Hub | "
    "Developed by Shivva Santhosh | "
    "Data Analyst (Gen AI) — Round 2"
)
