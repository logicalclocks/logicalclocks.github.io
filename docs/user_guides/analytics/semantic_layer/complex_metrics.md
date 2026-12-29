---
description: How to write filtered metrics, ratios, running totals, period over period comparisons, averages of totals and semi-additive metrics as MetricFlow SQL calculations, with a calendar feature group for periods without rows.
---

# Complex Metrics { #semantic-complex-metrics }

Every metric is one SQL expression, with the extensions of MetricFlow SQL: `AGG` to read another metric, `OVER` for a window over a metric, `PER` to aggregate in two steps, and `WITH FILL` for periods without rows.
[MetricFlow's SQL extensions](https://github.com/dbt-labs/metricflow/blob/v2/docs/sql_extensions.md) are the full reference, and [Common patterns](https://github.com/dbt-labs/metricflow/blob/v2/docs/common_patterns.md) has more, such as role-playing dimensions, SCD Type 2 dimensions and active users.
The examples extend the `orders` dataset of [Write definitions][semantic-define-metrics], and each expression goes under its `calculations:`.

Because a metric is SQL, write it in a query first, with the [query page][semantic-query-ui] or `hops semantic query`, and move it into the YAML once it returns what you expect.

## Filtered metrics { #semantic-complex-filtered }

`FILTER` aggregates only the rows that match:

```yaml
- name: large_order_count
  expr: COUNT(*) FILTER (WHERE is_large)
- name: completed_revenue
  expr: SUM(amount) FILTER (WHERE status = 'completed')
```

A query filters a metric the same way, without a definition: `AGG(revenue) FILTER (WHERE status = 'returned')`.

## Ratios { #semantic-complex-ratios }

A ratio reads its metrics with `AGG`, and is computed at the grain of each query, never as an average of finer rows:

```yaml
- name: avg_order_value
  expr: CAST(AGG(revenue) AS DOUBLE) / NULLIF(AGG(order_count), 0)
- name: large_order_share
  expr: CAST(AGG(large_order_count) AS DOUBLE) / NULLIF(AGG(order_count), 0)
```

Write every ratio in this form:

- `CAST(... AS DOUBLE)` keeps the fraction: Trino divides whole numbers as whole numbers, so `AGG(large_order_count) / AGG(order_count)` over 2 large orders of 5 is 0, where `large_order_share` is 0.4.
  A build warns of a division of whole numbers with `INTEGER_DIVISION`, and stays valid.
- `NULLIF(..., 0)` makes the ratio NULL for a group whose denominator is 0, where Trino would answer Infinity or NaN, and fail a query that divides whole numbers.

A distinct count, such as `buyers: COUNT(DISTINCT customer_id)`, is computed at the grain of each query too, so it is right at every grain.
A ratio of two facts goes in a constellation, such as `paid_share` in `sales`, with `expr: CAST(AGG(paid) AS DOUBLE) / NULLIF(AGG(revenue), 0)`.

## Windows over a metric { #semantic-complex-windows }

A window function can run over `AGG`.
`PARTITION BY EXCLUDING ordered_day` partitions by every column the query groups by except `ordered_day`, so one definition gives a running total per country, per status, or overall:

```yaml
- name: running_revenue
  expr: >-
    SUM(AGG(revenue)) OVER (
      PARTITION BY EXCLUDING ordered_day
      ORDER BY ordered_day
      ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
```

```sql
SELECT customer.country, ordered_day, AGG(running_revenue)
FROM orders
GROUP BY 1, 2
ORDER BY 1, 2
```

A window is computed at the grain it orders by, so a query of `running_revenue` groups by `ordered_day`.
The [catalog][semantic-query-discover] lists that column in the metric's `groupBy`, and `list_metrics` in `group_by`.
A query that does not is refused with MetricFlow's message that the `GROUP BY` must include `ordered_day`.
For a running total by month, declare a second calculation ordered by a month column.

## A calendar dataset { #semantic-complex-calendar }

A day without orders has no row in `orders`.
A period that must exist in a result, for a comparison with the year before or an average over every day, comes from a calendar: a feature group with one row per day, and a relationship to it.

```python
import hopsworks
import pandas as pd


project = hopsworks.login()
fs = project.get_feature_store()
days = pd.DataFrame({"day": pd.date_range("2020-01-01", "2030-12-31", freq="D").date})
calendar = fs.get_or_create_feature_group(
    name="calendar",
    version=1,
    primary_key=["day"],
    description="One row per day.",
)
calendar.insert(days)
```

```yaml
knowledge:
  datasets:
    - name: calendar
      source: ref('calendar')
      primary_key: [day]
      calculations:
        - name: month
          expr: DATE_TRUNC('month', day)
    - name: orders
      relationships:
        - name: ordered_on
          target: calendar
          key: [{name: day, expr: CAST(ordered_at AS DATE)}]
          always_matches: true
```

The second `orders` entry has no `source`, so it adds the relationship to the `orders` dataset of `models/shop.yml`.
`always_matches: true` says every order's day is in the calendar, so keep the calendar's range wider than the data's.

## Period over period { #semantic-complex-period }

`LAG` over the months of the calendar reads the same month a year earlier, also when that month had no orders:

```yaml
- name: revenue_last_year
  expr: >-
    SUM(LAG(AGG(revenue), 12) OVER (
          PARTITION BY EXCLUDING ordered_on.month
          ORDER BY ordered_on.month)
        PER (ordered_on.month WITH FILL))
- name: revenue_growth_yoy
  expr: CAST(AGG(revenue) AS DOUBLE) / NULLIF(AGG(revenue_last_year), 0) - 1
```

```sql
SELECT ordered_on.month, AGG(revenue), AGG(revenue_last_year), AGG(revenue_growth_yoy)
FROM orders
GROUP BY 1
ORDER BY 1
```

`PER (ordered_on.month WITH FILL)` computes the inner aggregate per month of the calendar between the first and the last month with orders, so `LAG(..., 12)` counts calendar months, not months with rows.

## Averages of totals { #semantic-complex-per }

`PER` aggregates in two steps: the inner aggregate per `PER` key and the query's `GROUP BY`, then the outer one over those results.

```yaml
- name: avg_spend_per_customer
  expr: AVG(SUM(amount) PER (customer_id))
- name: avg_daily_revenue
  expr: AVG(COALESCE(AGG(revenue), 0) PER (ordered_on.day WITH FILL))
```

`avg_daily_revenue` counts a day without orders as 0, since `WITH FILL` adds it from the calendar and `COALESCE` gives it a value.

## Semi-additive metrics { #semantic-complex-semi-additive }

A balance adds up across accounts and not across days.
Over a dataset `balances` with one row per account and day:

```yaml
- name: closing_balance
  expr: MAX_BY(SUM(balance) PER (balance_date), balance_date)
```

The inner `SUM` totals each day; `MAX_BY` keeps the last day's total of each group the query asks for.

Conversion metrics are not in MetricFlow v2 yet.
