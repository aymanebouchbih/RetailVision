# RetailVision in Power BI Desktop

Open [RetailVision-Public.pbix](RetailVision-Public.pbix) in Power BI Desktop. It contains only 314 month and market combinations, with gross and net revenue in GBP. The four measures are calculated from those totals. No external connection is needed. December 2011 ends on the 9th. The original detailed workbook stays local.

To recreate the public dashboard run `python powerbi/public_report.py` after the export below. Open .local/modern/RetailVision-Public.pbip, refresh the Revenue table and save as a PBIX. This separate, aggregate-only model does not need access to the detailed tables after generation.

## Full analytical model for local use

The included RetailVision.pbip and 25 measures describe the detailed star schema. It is separate from the public dashboard. Keep detailed exports and any refreshed PBIX containing invoice-level information outside Git.

## Refresh from CSV

1. From the repository root run `python -m etl.publish` against the loaded database. It generates five UTF-8 CSV files under data/export.
2. In Desktop use Transform data → Data source settings to change each source to the new absolute path. An alternative is to open a new blank query per file, paste the corresponding .pq expression in Advanced Editor and update the File.Contents path. Use en-US decimal and ISO date parsing.
3. Use Refresh. Confirm the accepted line count with query 30 before interpreting cards. No database password is embedded in the scripts.

## PostgreSQL alternative

Create a blank function query named Warehouse from PostgreSQL.pq. Connect with database authentication to 127.0.0.1:55432, database retail, user retail, password from the local environment. Define each table with `Warehouse("fact_sales")` or its dimension name. Add sku_key in fact_sales and dim_product with the same Binary.ToText step as the CSV queries. Keep raw SKU text for display. The hidden hexadecimal key avoids case folding during the relationship lookup.

## Model and additional report pages

Single-direction one-to-many relationships run from customer, country_id, day and sku_key in the four dimensions to their namesakes in fact_sales. Mark dim_date as a date table on day. Use dimension fields in slicers. The 25 measures are documented in measures.dax. The file is a DAX query, so use the query editor's model update command to persist definitions in a new model.

* Overview — Net Revenue, Gross Sales, Credits and Credit Rate cards. Use month and country for the two charts in the desktop file.
* Customer behaviour — compare Repeat Rate with Customers by month. A multi-month selection recomputes distinct buyers.
* Catalog — put sku and product on matrix rows. Sort descending by Gross Sales and add Product Share and Units Reversed.
* Audit — compare Anonymous Share and Lines by month, then reconcile to PostgreSQL.

The editable full model uses a generic C:\RetailVision\data\export path. For a different directory, use Data source settings or set RV_EXPORT_PATH locally before running `python powerbi/generate.py`. Avoid committing personalised paths. [Power BI project layout](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report).
