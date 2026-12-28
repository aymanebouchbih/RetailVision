# RetailVision

**Aymane Bouchbih · Data analytics portfolio**

How much revenue survives credits, which markets account for it, and how often do customers come back? RetailVision answers these questions from individual UK retail invoice lines. A PostgreSQL warehouse powers nine interactive views, five executed notebooks and a Power BI workbook.

![Executive dashboard with a three-month comparison](docs/screens/Overview.png)

## Power BI

![Power BI Desktop dashboard](docs/screens/PowerBI.jpg)

[Download the aggregate-only Power BI dashboard](https://github.com/aymanebouchbih/RetailVision/raw/refs/heads/main/powerbi/RetailVision-Public.pbix) · [Rebuild the full model locally](powerbi/README.md)

## What the data shows

The [French business review](reports/analyse.md) covers the **entire** observed period, 1 December 2010 through 9 December 2011. The dashboard opens on the last three complete months. Select **All** in the date menu to reconcile it with the review.

| Observed measure | Full snapshot |
|---|---:|
| Source rows | 541,909 |
| Accepted invoice lines | 534,129 |
| Gross sales | £10,642,110.80 |
| Credits | £893,979.73 |
| Net revenue | £9,748,131.07 |
| Positive invoices | 19,960 |
| Identified buyers | 4,338 |

The UK accounts for about 84% of net sales. Of identified buyers, 65.58% placed multiple orders during the window. These figures describe one retailer. Missing identifiers, duplicate ambiguity, non-merchandise fees and a partial final month limit generalisation. Costs are unavailable.

## Run locally

Use Docker Desktop with Linux containers and Compose v2. Start from the repository root with ports 3000, 8000 and 55432 available. Before the first launch run `python setup_env.py` once to generate a random local password in the ignored .env file. Alternatively copy .env.example to .env and fill POSTGRES_PASSWORD with a long random URL-safe value. The Windows launcher generates the file automatically with Python.

```sh
docker compose up --build
```

Open [RetailVision](http://localhost:3000), [API metadata](http://localhost:8000/meta) or [Swagger](http://localhost:8000/docs). Windows users can launch start.bat and stop.bat. Compose waits for PostgreSQL, runs the loader, checks the API and then starts Next.js. Use `docker compose logs etl` to inspect a first load. Stop with `docker compose down`. The database volume persists. This is a local portfolio application with no user authentication.

The ETL downloads the [UCI ZIP](https://archive.ics.uci.edu/static/public/352/online%2Bretail.zip), checks its digest and preserves both files in data/raw. For offline use place retail.zip or Online Retail.xlsx there before startup. See [input precedence](data/README.md). A changed workbook or transformation triggers an atomic replacement. Use `docker compose run --rm -e FORCE_LOAD=1 etl` for an intentional rebuild.

## Explore

* Change market or dates across pages. The comparison uses the immediately preceding window of equal length. The final source day is incomplete.
* Select a KPI on Overview or Sales, click a point for its dates, or select a market or SKU to narrow the scope. Reset restores the latest complete quarter-length window.
* Use the heatmaps, RFM table and product curve for investigation. Search and paginate detailed tables. Expand a panel and press Escape to return.
* Reports exports a PDF brief, a daily CSV and a workbook containing summary, daily and market sheets. All use the same filters.
* [Sales](docs/screens/Sales.png) · [Products](docs/screens/Products.png) · [Customers](docs/screens/Customers.png) · [Geography](docs/screens/Geography.png) · [Retention](docs/screens/Retention.png) · [Cancellations](docs/screens/Cancellations.png) · [Quality](docs/screens/Quality.png) · [Reports](docs/screens/Reports.png) · [Mobile](docs/screens/Overview-mobile.png) · [Light theme](docs/screens/Light.png)

## Architecture

```mermaid
flowchart LR
  A[UCI ZIP or workbook] --> B[Pandas and NumPy]
  B -->|psycopg COPY| C[(PostgreSQL raw)]
  C --> D[Staging decisions]
  D --> E[(Analytics star)]
  E --> F[FastAPI and SQLAlchemy]
  F --> G[Next.js and ECharts]
  F --> H[PDF / XLSX / CSV]
  E --> I[Python snapshot]
  I --> J[Jupyter notebooks]
  I --> K[Power BI Desktop]
  E -->|Power Query| K
```

[Warehouse, ERD and KPI contract](docs/model.md) · [DDL](sql/warehouse.sql) · [30 analytical queries](sql/business.sql) · [Power BI workbook](powerbi/RetailVision-Public.pbix) · [Power BI refresh guide](powerbi/README.md) · [Career materials in French](docs/portfolio.md) · [Verification log](PROGRESS.md)

## Development and reproduction

Use Python 3.11, Node 22 and PostgreSQL 16. Run commands in an activated virtual environment from the repository root. Run `python setup_env.py` before starting the database. Host-side Python reads POSTGRES_PASSWORD from .env or the environment. DATABASE_URL overrides the connection. The default host endpoint is 127.0.0.1:55432 with database and role retail.

```sh
docker compose up -d --wait db
python -m pip install -r requirements-dev.txt
python -m etl.run
python -m etl.publish
python -m nbconvert --execute --to notebook --inplace notebooks/*.ipynb
python -m pytest -q tests/test_data.py
python -m uvicorn backend.main:app --port 8000
```

In another terminal run `npm ci --prefix frontend` and `npm run dev --prefix frontend`. Run `npm run build --prefix frontend` for a production check. With the application running and Google Chrome installed, `python tests/browser.py` checks all routes at three widths and updates screenshots. Run `python tests/interactions.py` to check the filtered download journey. Use `docker compose run --rm etl python -m etl.publish` to regenerate the CSV and notebook snapshot from containers. The publication step also regenerates reports/analyse.md on the mounted reports directory.

Each notebook reads the same PostgreSQL-derived snapshot. The order is [audit](notebooks/01_Audit.ipynb), [monthly trends](notebooks/02_Seasonality.ipynb), [Pareto](notebooks/03_Pareto.ipynb), [RFM and retention](notebooks/04_Customers.ipynb), then [geography and credits](notebooks/05_Markets.ipynb).

## Attribution

D. Chen, [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository, 2015, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Aymane Bouchbih filtered duplicates and invalid amounts, normalised dimensions and derived aggregates. The public PBIX contains only monthly sales totals by market. The source workbook, customer IDs, invoice lines, private data exports and local connection settings are excluded from this repository. The basemap uses [Natural Earth](https://www.naturalearthdata.com/) public domain country boundaries with reduced attributes. No paid service or machine learning is involved.



