---
description: The ecommerce semantic layer blueprint of the Hopsworks Factory, which builds an online shop's orders as feature groups, a semantic project of sales metrics and a chat app in which an LLM turns questions into MetricFlow SQL.
---

# Ecommerce Blueprint { #semantic-ecommerce-blueprint }

The Factory's **Analytics > Blueprints > Ecommerce orders semantic layer** builds a complete semantic layer for an online shop's sales, from generated data to a chat app.
It is the canonical example of a semantic layer on Hopsworks: metrics defined once over feature groups and sliced by any time range, region, customer group, product or channel.

The build creates:

- four feature groups of generated orders, written by a backfill of two years and a daily job;
- the semantic project named after `<name>` with hyphens turned into underscores, such as `ecommerce_semantic` for `ecommerce-semantic`, with the blueprint's definitions: four datasets, a constellation and three saved queries;
- the app `<name>-chat`, where questions in plain language are translated by an LLM into MetricFlow SQL.

## Build it { #semantic-ecommerce-blueprint-build }

Only a Data owner of the project builds it, since its chat app queries the semantic layer as each member who opens it, see [Query from an app][semantic-apps-create].
For anyone else the build stops before it asks anything, with a message that names the factory and the project.

=== "UI"

    In the project's **Factory**, open **New > Analytics > Blueprints** and pick **Ecommerce orders semantic layer**.
    The form asks for the name (`ecommerce-semantic` by default), the repository, and the LLM of the chat app.
    **Create** starts the build in the Terminal, where Claude Code runs `/hops-semantic-layer <name>`, and the Factory shows its phases.

=== "CLI"

    ```bash
    hops factory run analytics-semantic --preset ecommerce-orders-example
    ```

The build runs six phases, recorded in the system's `system.yaml`:

| Phase | Does |
| --- | --- |
| Test the generator and app | Runs the tests of the generator and of the app's translator. |
| Backfill history | Writes two years of history up to the last midnight (UTC) with the job `<name>-backfill`. |
| Register and compile metrics | Registers the definitions as the semantic project and compiles it; `hops semantic test` runs every metric once. |
| Reconcile metrics | Checks that the totals of nine metrics equal SQL over the feature groups, to the cent, and runs the saved queries. |
| Deploy the chat app | Deploys `<name>-chat` and smoke-tests it. |
| Schedule the daily job | Schedules `<name>-daily`, which writes each new day. |

## The data { #semantic-ecommerce-blueprint-data }

The generator writes a star schema around order lines, each table an offline Delta feature group tagged `analytics_table` `{"layer": "gold"}`.

| Feature group | One row per | Columns |
| --- | --- | --- |
| `ecommerce_order_items` | order line | `order_id`, `customer_id`, `product_id`, `ordered_at`, `status`, `quantity`, `unit_price`, `gross_amount`, `discount_amount`, `net_amount`, `cost_amount`, `profit_amount` |
| `ecommerce_orders` | order | `customer_id`, `ordered_at`, `channel`, `payment_method`, `promotion`, `status`, `customer_type`, `item_count`, `units`, the order's amounts and `shipping_fee` |
| `ecommerce_customers` | customer | `region`, `country`, `city`, `segment`, `loyalty_tier`, `acquisition_channel`, `signup_ts`, `signup_month` |
| `ecommerce_products` | product | `product_name`, `category`, `subcategory`, `brand`, `price_band`, `list_price`, `unit_cost`, `launched_at` |

The two years hold about 160,000 orders.
Volume grows about 30% a year, faster in Asia Pacific and Latin America; weekends are busier, January is quiet, November and December peak around Black Friday and Cyber Monday, and site-wide sales discount most orders on their days.
Every row is a function of its day, so a replayed day rewrites the same rows.

## The metrics { #semantic-ecommerce-blueprint-metrics }

All money is in USD, without shipping, and relates as `gross_sales - discounts - returns = revenue` and `revenue - cost_of_goods_sold = gross_profit`.
Cancelled orders count in no money metric; a returned order is refunded in full.

| Table | Kind | Metrics |
| --- | --- | --- |
| `order_items`, a dataset of order lines | Money and units | `revenue` (net revenue), `gross_sales`, `discounts`, `returns`, `cost_of_goods_sold`, `gross_profit`, `units_sold` |
| `order_items` | Ratios | `gross_margin`, `discount_rate` |
| `order_items` | Windows, grouped by `ordered_date` | `revenue_trailing_28d`, `revenue_last_year`, `revenue_growth_yoy` |
| `orders`, a dataset of orders | Counts | `orders` (not cancelled), `completed_orders`, `returned_orders`, `cancelled_orders`, `all_orders`, `buyers` |
| `orders` | Ratios and money | `return_rate`, `cancellation_rate`, `shipping_revenue` |
| `customers` | Counts | `new_customers`, by `signup_ts` |
| `sales`, a constellation of order lines and orders | Metrics that divide one by the other | `revenue`, `units_sold`, `orders`, `completed_orders`, `buyers`, `average_order_value`, `units_per_order`, `revenue_per_buyer` |

An order line reaches its order, customer and product in one hop: `order.channel`, `customer.region`, `product.category`.
The `sales` constellation groups by the roles `ordered_at`, `customer`, `channel`, `payment_method`, `promotion` and `customer_type`, and not by product, which orders do not have.
The saved queries are `revenue_by_region_monthly`, `category_performance_quarterly` and `segment_overview_quarterly`.

```bash
hops semantic query ecommerce_semantic "SELECT DATE_TRUNC('quarter', ordered_at) AS quarter, customer.segment AS segment, AGG(revenue) AS revenue, AGG(average_order_value) AS aov FROM sales WHERE ordered_at >= TIMESTAMP '2026-01-01 00:00:00' GROUP BY 1, 2 ORDER BY 1, 2"
hops semantic query ecommerce_semantic "SELECT DATE_TRUNC('month', ordered_date) AS month, AGG(revenue_growth_yoy) AS growth FROM order_items GROUP BY 1 ORDER BY 1"
hops semantic query ecommerce_semantic --saved-query category_performance_quarterly
```

## The chat app { #semantic-ecommerce-blueprint-chat }

`<name>-chat` answers questions such as "net revenue by region per quarter this year" or "which customer segment had the highest average order value last quarter?".
Each answer shows one sentence on what the query shows, the query itself, a chart, the rows and the SQL; a follow-up such as "only Europe" refines the previous query.
**Edit query** changes an answer's metrics, group-bys, filters and time range and runs it again, and **Build a query** writes one from scratch, both without the LLM.

The LLM is a model of the project's LLM gateway, which the app calls with its own key: the blueprint's form picks it, the project default model unless another is chosen.
No endpoint or API key is asked for or saved.
Without a usable model, when the cluster has no LLM gateway or the project has no default model, the app answers no questions but its query builder works, and its page says why.
A Data owner sets the project default model and registers providers in the project settings, under **LLM Gateway**; the app follows a new default within five minutes, with no restart.

The LLM writes the query, never the answer:

- it sees the semantic project's catalog, each table's metrics and the fields they are grouped and filtered by, with the values of each text field that has at most 60 of them, and the question, and no other data;
- it answers with a JSON plan of a table, metrics, group-bys, filters, a time range, an order and a limit;
- the app refuses a name the catalog lacks and a filter value a field does not take, writes the plan as MetricFlow SQL itself, with names from the catalog and values as literals, and has the semantic layer compile it before it runs; a refused plan or statement goes back to the LLM once, with the reason;
- the query runs through the semantic layer as the member who asks.

Each member sees only what they can read themselves, the listed field values included, whoever started the app.
The build creates the app with `--semantic-access`, which only a Data owner can turn on, and the app reads the member's token from each request, see [Query from an app][semantic-apps].
A request without a token is answered 401 with a message: a visitor with a public link to the app can open its page and reads no data.
