import duckdb
from pathlib import Path

base = Path(__file__).parent

con = duckdb.connect()

file_path = (base / "clean_orders.csv").as_posix()

con.execute(f"""
    CREATE VIEW clean_orders AS
    SELECT *
    FROM read_csv_auto('{file_path}')
""")


# Create launch_orders view
con.execute("""
CREATE OR REPLACE TEMP VIEW launch_orders AS
SELECT *
FROM clean_orders
WHERE CAST(created_at_ist AS TIMESTAMP)
      >= TIMESTAMP '2026-09-28 00:00:00';
""")

print("Launch orders view created successfully!")


# Verify launch_orders
check_query = """
SELECT
    COUNT(*) AS total_orders
FROM launch_orders;
"""

print(con.execute(check_query).df())

import pandas as pd
import json
from pathlib import Path

base = Path(__file__).parent

# Load rider costs and stores
rider_costs = pd.read_csv(
    base / "cost_rider_by_hour.csv"
)

stores = pd.read_csv(
    base / "stores.csv"
)

# Load cost sheet
with open(base / "cost_sheet.json", encoding="utf-8") as f:
    cost_sheet = json.load(f)

# Register data with DuckDB
con.register("rider_costs", rider_costs)
con.register("stores", stores)

# Read actual costs
gross_margin = float(cost_sheet["gross_margin_on_goods"])
packaging = float(cost_sheet["packaging_cost_per_order"])

night_store_cost = float(
    cost_sheet["night_store_cost_per_store_per_night_inr"]
)

# Verify all hours have rider costs
missing_costs = con.execute("""
    SELECT DISTINCT o.hour_ist
    FROM launch_orders o
    LEFT JOIN rider_costs r
        ON o.hour_ist = r.hour
    WHERE r.hour IS NULL
""").fetchall()

assert not missing_costs, f"Missing rider costs: {missing_costs}"

# Create order economics view
con.execute(f"""
CREATE OR REPLACE TEMP VIEW order_economics AS

SELECT
    o.*,

    r.rider_cost_per_order,

    (
        {gross_margin} *
        (o.gmv - o.discount + o.refund_gmv)
        + o.delivery_fee
    ) AS net_revenue,

    (
        {gross_margin} *
        (o.gmv - o.discount + o.refund_gmv)
        + o.delivery_fee
        - r.rider_cost_per_order
        - {packaging}
    ) AS variable_contribution

FROM launch_orders o

LEFT JOIN rider_costs r
    ON o.hour_ist = r.hour
""")

print("Order economics view created successfully!")

# Create night store costs view
con.execute(f"""
CREATE OR REPLACE TEMP VIEW night_store_costs AS

SELECT
    s.city,

    COUNT(*) * {night_store_cost} AS total_store_cost

FROM stores s

CROSS JOIN generate_series(
    DATE '2026-09-28',
    DATE '2026-11-22',
    INTERVAL '1 day'
) AS calendar(night_date)

WHERE LOWER(
    CAST(s.night_enabled AS VARCHAR)
) = 'true'

GROUP BY s.city
""")

print("Night store costs view created successfully!")

print("\nChecking order economics:")

print(con.execute("""
    SELECT
        COUNT(*) AS orders,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(variable_contribution), 2) AS variable_margin
    FROM order_economics
""").df())

print("\nChecking night store costs:")

print(con.execute("""
    SELECT *
    FROM night_store_costs
    ORDER BY city
""").df())


# Register original raw orders for Q10 and Q11

raw_orders = pd.read_csv(
    base / "orders.csv",
    low_memory=False
)

con.register("raw_orders", raw_orders)

print("Raw orders registered successfully!")

# Register experiment assignments

assignments = pd.read_csv(
    base / "experiment_assignment.csv"
)

print("\nExperiment columns:")
print(assignments.columns.tolist())

# Identify experiment group column
possible_columns = [
    "experiment_group",
    "group",
    "variant",
    "assignment",
    "treatment_group"
]

group_col = next(
    (
        c for c in assignments.columns
        if c.lower() in possible_columns
    ),
    None
)

if group_col is None:
    raise ValueError(
        "Experiment group column not found"
    )

assignments = assignments.rename(
    columns={group_col: "experiment_group"}
)

# Check unique customer assignments
assert not assignments["customer_id"].duplicated().any(), (
    "Duplicate customer assignments found"
)

con.register("assignments", assignments)

print("Experiment assignments registered successfully!")

# Question 1
query1 = """
SELECT COUNT(*) AS delivered_orders
FROM clean_orders;
"""

print("QUESTION 1: TOTAL DELIVERED ORDERS")
print(con.execute(query1).df())

# Question 2
query2 = """
SELECT
    city,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM clean_orders
WHERE CAST(created_at_ist AS TIMESTAMP)
      >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY city
ORDER BY net_gmv DESC;
"""

print("\nQUESTION 2: NET GMV BY CITY SINCE LAUNCH")
print(con.execute(query2).df())


# Question 3
query3 = """
SELECT
    COUNT(*) AS total_orders,

    SUM(
        CASE
            WHEN hour_band = 'Night' THEN 1
            ELSE 0
        END
    ) AS night_orders,

    SUM(
        CASE
            WHEN hour_band = 'Day' THEN 1
            ELSE 0
        END
    ) AS day_orders,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN hour_band = 'Night' THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_order_percentage

FROM clean_orders

WHERE CAST(created_at_ist AS TIMESTAMP)
      >= TIMESTAMP '2026-09-28 00:00:00';
"""

print("\nQUESTION 3: NIGHT ORDER SHARE")
print(con.execute(query3).df())



# Question 4
query4 = """
SELECT
    hour_band,

    COUNT(*) AS total_orders,

    ROUND(
        SUM(gmv), 2
    ) AS total_gmv,

    ROUND(
        AVG(gmv), 2
    ) AS average_order_value

FROM clean_orders

WHERE CAST(created_at_ist AS TIMESTAMP)
      >= TIMESTAMP '2026-09-28 00:00:00'

GROUP BY hour_band

ORDER BY hour_band;
"""

print("\nQUESTION 4: AVERAGE ORDER VALUE")
print(con.execute(query4).df())

query5 = """
SELECT
    hour_band,

    COUNT(*) AS total_orders,

    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,

    COUNT(*) FILTER (
        WHERE delivered_minutes > promised_minutes
    ) AS late_orders,

    COUNT(*) FILTER (
        WHERE delivered_minutes IS NULL
    ) AS missing_delivery_times,

    ROUND(
        100.0 *
        COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_percentage

FROM launch_orders

GROUP BY hour_band
ORDER BY hour_band;
"""

print("\nQ5: ON-TIME DELIVERY")
print(con.execute(query5).df())

query6 = """
WITH order_summary AS (
    SELECT
        hour_band,
        COUNT(*) AS total_orders,

        SUM(gmv) AS total_gmv,
        SUM(discount) AS total_discount,
        SUM(refund_gmv) AS total_refunds,

        SUM(net_revenue) AS total_net_revenue,

        SUM(rider_cost_per_order) AS total_rider_cost,

        SUM(variable_contribution) AS variable_margin

    FROM order_economics
    GROUP BY hour_band
),

fixed_cost AS (
    SELECT
        SUM(total_store_cost) AS night_fixed_cost
    FROM night_store_costs
)

SELECT
    o.hour_band,
    o.total_orders,

    ROUND(o.total_net_revenue, 2) AS net_revenue,

    ROUND(
        CASE
            WHEN o.hour_band = 'Night'
            THEN o.variable_margin - f.night_fixed_cost
            ELSE o.variable_margin
        END,
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            CASE
                WHEN o.hour_band = 'Night'
                THEN o.variable_margin - f.night_fixed_cost
                ELSE o.variable_margin
            END
        ) / NULLIF(o.total_orders, 0),
        2
    ) AS contribution_margin_per_order

FROM order_summary o
CROSS JOIN fixed_cost f

ORDER BY o.hour_band;
"""

print("\nQ6: CONTRIBUTION MARGIN")
print(con.execute(query6).df())

query7 = """
WITH city_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(variable_contribution) AS variable_margin

    FROM order_economics

    WHERE hour_band = 'Night'

    GROUP BY city
)

SELECT
    c.city,
    c.night_orders,

    ROUND(
        c.variable_margin - COALESCE(s.total_store_cost, 0),
        2
    ) AS total_night_margin,

    ROUND(
        (
            c.variable_margin -
            COALESCE(s.total_store_cost, 0)
        ) / NULLIF(c.night_orders, 0),
        2
    ) AS margin_per_night_order

FROM city_orders c

LEFT JOIN night_store_costs s
    ON c.city = s.city

ORDER BY margin_per_night_order ASC;
"""

print("\nQ7: NIGHT MARGIN BY CITY")
print(con.execute(query7).df())

query8 = """
WITH customer_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count

    FROM launch_orders

    WHERE hour_band = 'Night'

    GROUP BY customer_id
)

SELECT
    COUNT(*) AS night_customers,

    COUNT(*) FILTER (
        WHERE night_order_count >= 2
    ) AS repeat_customers,

    ROUND(
        100.0 *
        COUNT(*) FILTER (
            WHERE night_order_count >= 2
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_repeat_rate

FROM customer_orders;
"""

print("\nQ8: NIGHT REPEAT RATE")
print(con.execute(query8).df())

query9 = """
SELECT
    hour_band,

    ROUND(SUM(gmv), 2) AS total_gmv,

    ROUND(
        -SUM(refund_gmv),
        2
    ) AS refunded_gmv,

    ROUND(
        100.0 * -SUM(refund_gmv)
        / NULLIF(SUM(gmv), 0),
        2
    ) AS refund_rate_percentage

FROM launch_orders

GROUP BY hour_band
ORDER BY hour_band;
"""

print("\nQ9: REFUND RATE")
print(con.execute(query9).df())


query10 = """
SELECT
    COUNT(*) AS raw_rows,

    COUNT(DISTINCT order_id) AS unique_order_ids,

    COUNT(*) - COUNT(DISTINCT order_id)
        AS duplicates_removed

FROM raw_orders;
"""

print("\nQ10: DUPLICATE ORDERS")
print(con.execute(query10).df())

query11 = """
SELECT
    COUNT(*) AS total_raw_rows,

    COUNT(*) FILTER (
        WHERE TRIM(CAST(created_at AS VARCHAR))
              LIKE '%Z'
    ) AS utc_timestamp_rows

FROM raw_orders;
"""

print("\nQ11: UTC TIMESTAMPS")
print(con.execute(query11).df())


query12 = """
WITH assignment_users AS (
    SELECT DISTINCT
        customer_id,
        experiment_group
    FROM assignments
),

user_orders AS (
    SELECT
        a.customer_id,
        a.experiment_group,

        COUNT(o.order_id) AS night_orders

    FROM assignment_users a

    LEFT JOIN launch_orders o
        ON a.customer_id = o.customer_id
       AND o.hour_band = 'Night'

    GROUP BY
        a.customer_id,
        a.experiment_group
),

group_results AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,

        AVG(night_orders) AS orders_per_user

    FROM user_orders
    GROUP BY experiment_group
)

SELECT
    experiment_group,
    assigned_users,
    total_night_orders,

    ROUND(
        orders_per_user,
        4
    ) AS night_orders_per_user

FROM group_results

ORDER BY experiment_group;
"""

print("\nQ12: EXPERIMENT RESULTS")
experiment_result = con.execute(query12).df()

print(experiment_result)

# Calculate percentage lift
experiment_result["experiment_group"] = (
    experiment_result["experiment_group"]
    .astype(str)
    .str.strip()
    .str.lower()
)

free = experiment_result.loc[
    experiment_result["experiment_group"] == "free_delivery",
    "night_orders_per_user"
]

control = experiment_result.loc[
    experiment_result["experiment_group"] == "control",
    "night_orders_per_user"
]

if len(free) == 1 and len(control) == 1 and control.iloc[0] > 0:
    lift = (
        (free.iloc[0] - control.iloc[0])
        / control.iloc[0]
    ) * 100

    print(f"\nFree Delivery Lift: {lift:.2f}%")
else:
    print(
        "\nCheck experiment group labels or control denominator."
    )