import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path

base = Path(__file__).parent

# Load required files
orders = pd.read_csv(
    base / "clean_orders.csv"
)

assignments = pd.read_csv(
    base / "experiment_assignment.csv"
)

# Keep orders placed since launch
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

orders = orders[
    orders["created_at_ist"]
    >= pd.Timestamp("2026-09-28")
]

# Select night orders
night_orders = orders[
    orders["hour_band"] == "Night"
]

# Count night orders per customer
customer_counts = (
    night_orders.groupby("customer_id")
    .size()
    .rename("night_orders")
)

# Include assigned users who never ordered
experiment = assignments.merge(
    customer_counts,
    left_on="customer_id",
    right_index=True,
    how="left"
)

experiment["night_orders"] = (
    experiment["night_orders"].fillna(0)
)

# Separate experiment groups
free = experiment[
    experiment["experiment_group"] == "free_delivery"
]["night_orders"]

control = experiment[
    experiment["experiment_group"] == "control"
]["night_orders"]

# Check randomization ratio
observed = np.array([len(free), len(control)])
expected = np.repeat(observed.sum() / 2, 2)

chi2, randomization_p = stats.chisquare(
    observed,
    f_exp=expected
)

print("========== RANDOMIZATION CHECK ==========")
print("Free Delivery Users:", len(free))
print("Control Users:", len(control))
print("Randomization p-value:", randomization_p)

# Compare average night orders per user
free_mean = free.mean()
control_mean = control.mean()

lift = (
    (free_mean - control_mean) / control_mean
) * 100

print("\n========== EXPERIMENT RESULTS ==========")

print("Free Delivery Orders/User:", round(free_mean, 4))
print("Control Orders/User:", round(control_mean, 4))
print("Percentage Lift:", round(lift, 2))

# Welch's t-test
t_stat, p_value = stats.ttest_ind(
    free,
    control,
    equal_var=False
)

print("\n========== SIGNIFICANCE TEST ==========")

print("T-statistic:", t_stat)
print("P-value:", p_value)

# Confidence interval for absolute difference
difference = free_mean - control_mean

standard_error = np.sqrt(
    free.var(ddof=1) / len(free)
    + control.var(ddof=1) / len(control)
)

ci_lower = difference - 1.96 * standard_error
ci_upper = difference + 1.96 * standard_error

print("\n========== 95% CONFIDENCE INTERVAL ==========")

print("Difference:", round(difference, 4))
print("Lower Bound:", round(ci_lower, 4))
print("Upper Bound:", round(ci_upper, 4))

if p_value < 0.05:
    print("\nResult: Statistically significant difference")
else:
    print("\nResult: Not statistically significant")
    
    # NIGHT CONVERSION ANALYSIS

experiment["converted"] = (
    experiment["night_orders"] > 0
).astype(int)

conversion = experiment.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "count"),
    converted_users=("converted", "sum")
)

conversion["conversion_rate"] = (
    conversion["converted_users"]
    / conversion["assigned_users"]
    * 100
)

print("\n========== CONVERSION ANALYSIS ==========")
print(conversion.round(2))

# Statistical significance of conversion difference
from statsmodels.stats.proportion import proportions_ztest

counts = conversion.loc[
    ["free_delivery", "control"],
    "converted_users"
].to_numpy()

sample_sizes = conversion.loc[
    ["free_delivery", "control"],
    "assigned_users"
].to_numpy()

z_stat, p_value = proportions_ztest(
    counts,
    sample_sizes
)

print("\nConversion Z-statistic:", round(z_stat, 4))
print("Conversion P-value:", p_value)

# EXPERIMENT AOV ANALYSIS

print("\n========== EXPERIMENT AOV ANALYSIS ==========")

# Attach experiment groups to night orders
night_with_groups = night_orders.merge(
    assignments[
        ["customer_id", "experiment_group"]
    ],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

# Calculate AOV by group
aov_results = night_with_groups.groupby(
    "experiment_group"
).agg(
    total_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    total_discount=("discount", "sum"),
    total_delivery_fees=("delivery_fee", "sum")
)

aov_results["aov"] = (
    aov_results["total_gmv"]
    / aov_results["total_orders"]
)

print(aov_results.round(2))

# AOV difference
free_aov = aov_results.loc[
    "free_delivery", "aov"
]

control_aov = aov_results.loc[
    "control", "aov"
]

aov_difference = free_aov - control_aov

aov_lift = (
    aov_difference / control_aov
) * 100

print("\nFree Delivery AOV:", round(free_aov, 2))
print("Control AOV:", round(control_aov, 2))

print("AOV Difference:", round(aov_difference, 2))
print("AOV Percentage Difference:", round(aov_lift, 2))




# EXPERIMENT CONTRIBUTION MARGIN ANALYSIS

import json
import numpy as np
import pandas as pd
from scipy import stats

print("\n========== EXPERIMENT MARGIN ANALYSIS ==========")

# Load cost sheet
with open(base / "cost_sheet.json", encoding="utf-8") as f:
    cost_sheet = json.load(f)

gross_margin = float(cost_sheet["gross_margin_on_goods"])
packaging_cost = float(cost_sheet["packaging_cost_per_order"])

# Load rider costs
rider_costs = pd.read_csv(
    base / "cost_rider_by_hour.csv"
)

# Attach hourly rider costs
margin_orders = night_with_groups.merge(
    rider_costs,
    left_on="hour_ist",
    right_on="hour",
    how="left",
    validate="many_to_one"
)

# Validate costs
assert margin_orders["rider_cost_per_order"].notna().all(), (
    "Missing rider cost found"
)

# Calculate revenue using the same formula as Q6
margin_orders["net_revenue"] = (
    gross_margin *
    (
        margin_orders["gmv"]
        - margin_orders["discount"]
        + margin_orders["refund_gmv"]
    )
    + margin_orders["delivery_fee"]
)

# Variable contribution excludes fixed store costs
margin_orders["variable_margin"] = (
    margin_orders["net_revenue"]
    - margin_orders["rider_cost_per_order"]
    - packaging_cost
)

# Group-level financial summary
margin_results = margin_orders.groupby(
    "experiment_group"
).agg(
    total_orders=("order_id", "count"),
    total_revenue=("net_revenue", "sum"),
    total_variable_margin=("variable_margin", "sum")
)

margin_results["margin_per_order"] = (
    margin_results["total_variable_margin"]
    / margin_results["total_orders"]
)

print("\nMargin by Experiment Group:")
print(margin_results.round(2))

# Margin per assigned user, including zero-order users
user_margin = (
    margin_orders.groupby("customer_id")["variable_margin"]
    .sum()
    .rename("user_margin")
)

experiment_margin = assignments.merge(
    user_margin,
    left_on="customer_id",
    right_index=True,
    how="left",
    validate="one_to_one"
)

experiment_margin["user_margin"] = (
    experiment_margin["user_margin"].fillna(0)
)

free_margin = experiment_margin.loc[
    experiment_margin["experiment_group"] == "free_delivery",
    "user_margin"
]

control_margin = experiment_margin.loc[
    experiment_margin["experiment_group"] == "control",
    "user_margin"
]

difference = free_margin.mean() - control_margin.mean()

print("\n========== MARGIN PER ASSIGNED USER ==========")
print("Free Delivery:", round(free_margin.mean(), 2))
print("Control:", round(control_margin.mean(), 2))
print("Difference:", round(difference, 2))

# Welch's t-test
test = stats.ttest_ind(
    free_margin,
    control_margin,
    equal_var=False
)

# Approximate 95% confidence interval
se = np.sqrt(
    free_margin.var(ddof=1) / len(free_margin)
    + control_margin.var(ddof=1) / len(control_margin)
)

print("\n========== MARGIN SIGNIFICANCE ==========")
print("P-value:", test.pvalue)
print(
    "Approximate 95% CI:",
    round(difference - 1.96 * se, 2),
    "to",
    round(difference + 1.96 * se, 2)
)

if test.pvalue < 0.05:
    print("Statistically significant margin difference")
else:
    print("Margin difference is not statistically significant")
    
    
# WEEKLY NOVELTY EFFECT ANALYSIS

print("\n========== WEEKLY NOVELTY EFFECT ==========")

weekly_orders = night_with_groups.copy()

weekly_orders["created_at_ist"] = pd.to_datetime(
    weekly_orders["created_at_ist"]
)

launch_date = pd.Timestamp("2026-09-28")

# Week number since launch
weekly_orders["week"] = (
    (weekly_orders["created_at_ist"] - launch_date)
    .dt.days // 7
) + 1

# Keep the eight launch weeks
weekly_orders = weekly_orders[
    weekly_orders["week"].between(1, 8)
]

# Count orders by week and group
weekly_counts = weekly_orders.groupby(
    ["week", "experiment_group"]
).size().rename("orders").reset_index()

# Assigned-user counts
group_sizes = assignments.groupby(
    "experiment_group"
)["customer_id"].nunique()

# Calculate orders per assigned user each week
weekly_counts["assigned_users"] = (
    weekly_counts["experiment_group"].map(group_sizes)
)

weekly_counts["orders_per_user"] = (
    weekly_counts["orders"]
    / weekly_counts["assigned_users"]
)

# Compare the two groups
weekly_results = weekly_counts.pivot(
    index="week",
    columns="experiment_group",
    values="orders_per_user"
).fillna(0)

weekly_results["lift_percentage"] = (
    (
        weekly_results["free_delivery"]
        - weekly_results["control"]
    )
    / weekly_results["control"].replace(0, np.nan)
) * 100

print(weekly_results.round(4))

print("\nWeek 1 Lift:",
      round(weekly_results.loc[1, "lift_percentage"], 2))

print("Week 8 Lift:",
      round(weekly_results.loc[8, "lift_percentage"], 2))

# EXPERIMENT ASSIGNMENT DATE VALIDATION

print("\n========== ASSIGNMENT DATE VALIDATION ==========")

assignments_check = assignments.copy()

assignments_check["assigned_at"] = pd.to_datetime(
    assignments_check["assigned_at"],
    errors="raise",
    utc=True
).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)

print("\nEarliest assignment:")
print(assignments_check["assigned_at"].min())

print("\nLatest assignment:")
print(assignments_check["assigned_at"].max())

print("\nAssignments before launch:")
print(
    (
        assignments_check["assigned_at"]
        < pd.Timestamp("2026-09-28")
    ).sum()
)

print("\nAssignments on or after launch:")
print(
    (
        assignments_check["assigned_at"]
        >= pd.Timestamp("2026-09-28")
    ).sum()
)

# Compare night-order times with assignment times
validation = night_orders.merge(
    assignments_check[
        ["customer_id", "assigned_at"]
    ],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

print("\nNight orders before assignment:")
print(
    (
        validation["created_at_ist"]
        < validation["assigned_at"]
    ).sum()
)

print("\nNight orders on or after assignment:")
print(
    (
        validation["created_at_ist"]
        >= validation["assigned_at"]
    ).sum()
)

# Select night orders
night_orders = orders[
    orders["hour_band"] == "Night"
].copy()

# Preserve original experiment assignment records
assignments = assignments.copy()

# Convert assignment timestamps from UTC to IST
# Use this only if assigned_at is confirmed to be UTC
# Assignment date represents midnight IST
assignments["assigned_at_ist"] = pd.to_datetime(
    assignments["assigned_at"],
    format="%Y-%m-%d",
    errors="raise"
)

print("\nAssignment timestamp:")
print(assignments["assigned_at_ist"].min())

# Attach assignment information to night orders
night_orders = night_orders.merge(
    assignments[
        ["customer_id", "assigned_at_ist"]
    ],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

# Count orders before assignment
before_assignment = (
    night_orders["created_at_ist"]
    < night_orders["assigned_at_ist"]
).sum()

print("\nPre-assignment orders:", before_assignment)

# Keep only post-assignment orders
night_orders = night_orders[
    night_orders["created_at_ist"]
    >= night_orders["assigned_at_ist"]
].copy()

print("Valid experiment night orders:", len(night_orders))

print("\n========== CORRECTED EXPERIMENT SUMMARY ==========")

# Count valid night orders per customer
customer_counts = (
    night_orders.groupby("customer_id")
    .size()
    .rename("valid_night_orders")
)

# Include all assigned users
corrected = assignments.merge(
    customer_counts,
    left_on="customer_id",
    right_index=True,
    how="left",
    validate="one_to_one"
)

corrected["valid_night_orders"] = (
    corrected["valid_night_orders"].fillna(0)
)

# Summarize experiment groups
summary = corrected.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "count"),
    night_orders=("valid_night_orders", "sum"),
    orders_per_user=("valid_night_orders", "mean")
)

summary["conversion_rate"] = (
    corrected.assign(
        converted=corrected["valid_night_orders"] > 0
    )
    .groupby("experiment_group")["converted"]
    .mean()
    * 100
)

print(summary.round(4))

# Corrected frequency lift
free = summary.loc["free_delivery", "orders_per_user"]
control = summary.loc["control", "orders_per_user"]

lift = ((free / control) - 1) * 100

print("\nCorrected Frequency Lift:", round(lift, 2), "%")

print("\n========== RAW ASSIGNMENT TIMESTAMP CHECK ==========")

raw_assignments = pd.read_csv(
    base / "experiment_assignment.csv"
)

print("\nOriginal assignment timestamps:")
print(raw_assignments["assigned_at"].head(10))

print("\nUnique assignment timestamps:")
print(raw_assignments["assigned_at"].value_counts().head(10))

print("\nTimestamps ending in Z:")
print(
    raw_assignments["assigned_at"]
    .astype(str)
    .str.endswith("Z")
    .sum()
)