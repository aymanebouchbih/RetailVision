# Warehouse reference

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : day
    DIM_PRODUCT ||--o{ FACT_SALES : sku
    DIM_COUNTRY ||--o{ FACT_SALES : country_id
    DIM_CUSTOMER o|--o{ FACT_SALES : customer
    FACT_SALES {
        int line_id PK
        text invoice
        text sku FK
        int customer FK
        int country_id FK
        date day FK
        int hour
        int qty
        numeric price
        numeric net
        text kind
    }
```

## Data dictionary

| Object | Grain and fields |
|---|---|
| raw.lines | One Excel row. line_id is the sheet row including the header offset. invoice and sku are text to preserve codes. description is the source label. qty is signed. ordered_at is the original timestamp without a timezone. price is GBP per unit. customer is nullable. country is the billing market. duplicate marks subsequent exact matches across all eight source fields. |
| raw.runs | id, started, finished, status, loaded line count and fingerprint of workbook plus transformation code. Failures roll back the snapshot. |
| staging.lines | Source plus decision, applying duplicate before nonpositive price before zero quantity. kind uses the C prefix, then remaining negative quantities, then sales. |
| analytics.dim_date | day, month start, ISO weekday (Monday 1), year. Includes days without invoices. |
| analytics.dim_customer | customer ID and first_order across all positive lines. Credit-only customers have no first_order. No anonymous customer is inferred. |
| analytics.dim_product | Exact case-sensitive sku and most recent available product description, with SKU fallback. Service codes remain in revenue. |
| analytics.dim_country | Snapshot-specific integer country_id and original country. Reload dimensions and facts together. |
| analytics.fact_sales | Accepted line_id, invoice, four dimensional keys, local hour, qty, price, kind, generated net. |
| analytics.sales | Joined view with gross, credits, customer acquisition date and calendar attributes. The left join preserves unidentified purchases. |

## KPI contract

* Net GBP equals the signed sum of quantity times price. Gross sums positive values. Credits sum the absolute negative values. Gross minus credits must equal net before rounding. Financial totals include postage and adjustments with positive prices. No tax or margin assumptions.
* Orders count distinct positive invoices, buyers count distinct identified customers with a purchase. Average basket divides gross by orders. Units sold ignore negative quantities. Credit rate divides credits by gross. Cancellations count distinct C invoices. Credit timing follows the issue date. The original sale and the reason for a reversal are unknown.
* Repeat rate uses identified buyers with two or more distinct positive invoices in the selection. Next purchase is ordered by date and invoice. Same-day gaps are zero. RFM scores use quintiles of recency in days relative to the latest observed activity, frequency of orders and gross monetary value. IDs break ties. See query 7 for the segment rules.
* Cohorts use first observed purchase month globally, with membership restricted to buyers seen in that month within filters. Retention divides active members by that initial size. M0 equals 100%. Partial boundary months and left censoring affect interpretation. Acquisition distinguishes returning from first observed month, even for multiple orders in that month.
* Pareto accumulates gross by SKU descending, breaking ties by code. The first SKU crossing 80% is included. The seven-day moving average uses trading days. The previous period immediately precedes the selection and has the same number of calendar days. Missing baselines, zero denominators and the final partial day suppress growth. Trend buckets may end with a shorter interval.
* The source audit and run history always span the full file. The reconciliation table responds to filters. The map uses Natural Earth 110m, so small territories and non-geographic labels may appear only in the ranking.

