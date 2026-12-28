# RetailVision delivery record

| Phase | Evidence |
|---|---|
| 1 · Source | UCI ZIP preserved with SHA-256 f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b. Original workbook extracted. |
| 2 · ETL | 541,909 rows, 5,268 repeated rows, 2,512 additional rows excluded for nonpositive prices. 135,080 missing customer identifiers before cleaning. |
| 3 · Warehouse | PostgreSQL 16 loaded 534,129 lines. Independent Pandas check passed. A second run returned unchanged. |
| 4 · Analytics | All 30 queries executed. Pair analysis scoped to the 20 highest grossing SKUs to bound temporary storage. |
| 5 · API | Nine dashboard scopes and three export formats tested. Results cached by load timestamp, page and filters. Quality bypasses the cache. |
| 6 · UI | Next.js 16 webpack production build and TypeScript checks completed. |
| 7 · Workspaces | Desktop and mobile screenshots for all nine views. Light theme captured on France. |
| 8 · BI | Five notebooks executed with saved charts. Desktop imported the CSV star using a case-safe SKU key. Native PBIX saved, archive verified, two visuals and embedded model present. The separate PBIP uses the exported native layout and has not been reopened after regeneration. |
| 9 · Validation | 19 pytest tests passed. One dependency warning from Starlette's AnyIO alias. Playwright passed at 1440, 768 and 390 px with no captured console errors. |
| 10 · Delivery | README, glossary, ERD, architecture, review, interview answers, LinkedIn draft and CV bullets included. No publication to an external service. |


## Final Compose smoke test

All three images built. The Compose startup completed with an existing PostgreSQL volume and workbook, ETL exit 0, API and DB healthy. Web, Swagger and metadata returned HTTP 200. Chrome downloaded PDF, XLSX and CSV after a market and month change. Search, pagination, SKU drill-down, filter reset and mobile navigation passed. A local curl measurement for the default Overview returned in 2.26 seconds, then 0.22 seconds on repeat. This is a single observation, not a load test. A clean host with empty volumes was not separately exercised.

## Public release
The detailed PBIX remains local. A separate Desktop dashboard uses 314 market-month aggregates, four KPI cards, a market slicer and three charts. The included generator recreates its Power BI project locally. The repository excludes credentials, raw inputs, transaction-level exports and the detailed PBIX.
