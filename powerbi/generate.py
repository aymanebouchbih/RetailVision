"""Generate editable Power BI project using the current local export directory."""

import csv
import os
import json
from pathlib import Path
from uuid import uuid4


root = Path(__file__).resolve().parent
data = root.parent / "data" / "export"
local_path = os.getenv("RV_EXPORT_PATH", r"C:\RetailVision\data\export")
report = root / "RetailVision.Report"
model = root / "RetailVision.SemanticModel"


def write(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf8")


write(
    root / "RetailVision.pbip",
    {
        "version": "1.0",
        "artifacts": [{"report": {"path": report.name}}],
        "settings": {"enableAutoRecovery": True},
    },
)
write(
    report / "definition.pbir",
    {"version": "4.0", "datasetReference": {"byPath": {"path": "../" + model.name}}},
)
write(model / "definition.pbism", {"version": "1.0", "settings": {}})
write(
    root / "theme.json",
    {
        "name": "RetailVision",
        "dataColors": ["#6366F1", "#10B981", "#8B5CF6", "#38BDF8", "#EF4444"],
        "background": "#111827",
        "foreground": "#F1F5F9",
        "tableAccent": "#6366F1",
    },
)
calc = [
    (
        "Net Revenue",
        "SUMX(fact_sales, fact_sales[price] * fact_sales[qty])",
        "Signed sales including all valued adjustments.",
    ),
    (
        "Gross Sales",
        "CALCULATE([Net Revenue], fact_sales[qty] > 0)",
        "Positive invoice lines.",
    ),
    ("Credits", "[Gross Sales] - [Net Revenue]", "Absolute value of negative lines."),
    ("Credit Rate", "DIVIDE([Credits], [Gross Sales])", "Credits as a share of gross."),
    (
        "Orders",
        "CALCULATE(DISTINCTCOUNT(fact_sales[invoice]), fact_sales[qty] > 0)",
        "Positive invoices.",
    ),
    (
        "Customers",
        "CALCULATE(DISTINCTCOUNTNOBLANK(fact_sales[customer]), fact_sales[qty] > 0)",
        "Identified buyers.",
    ),
    (
        "Units Sold",
        "CALCULATE(SUM(fact_sales[qty]),fact_sales[qty]>0)",
        "Positive quantity.",
    ),
    (
        "Units Reversed",
        "-CALCULATE(SUM(fact_sales[qty]),fact_sales[qty]<0)",
        "Absolute credited quantity.",
    ),
    ("Average Basket", "DIVIDE([Gross Sales],[Orders])", "Before credits."),
    ("Units per Order", "DIVIDE([Units Sold],[Orders])", "Gross volume per invoice."),
    (
        "Product Count",
        "DISTINCTCOUNT(fact_sales[sku])",
        "Active SKUs including services.",
    ),
    ("Markets", "DISTINCTCOUNT(fact_sales[country_id])", "Markets with activity."),
    ("Lines", "COUNTROWS(fact_sales)", "Accepted lines."),
    (
        "Anonymous Sales",
        "CALCULATE([Gross Sales],ISBLANK(fact_sales[customer]))",
        "No customer ID.",
    ),
    (
        "Anonymous Share",
        "DIVIDE([Anonymous Sales],[Gross Sales])",
        "Anonymous sales weight.",
    ),
    (
        "Cancellations",
        'CALCULATE(DISTINCTCOUNT(fact_sales[invoice]),fact_sales[kind]="cancellation")',
        "Distinct C invoices.",
    ),
    (
        "Cancelled Value",
        'CALCULATE([Credits],fact_sales[kind]="cancellation")',
        "Credits on C invoices.",
    ),
    (
        "Average Price",
        "DIVIDE([Gross Sales],[Units Sold])",
        "Volume weighted unit price.",
    ),
    (
        "Repeat Buyers",
        "COUNTROWS(FILTER(VALUES(dim_customer[customer]),NOT ISBLANK(dim_customer[customer]) && [Orders]>1))",
        "At least two orders.",
    ),
    ("Repeat Rate", "DIVIDE([Repeat Buyers],[Customers])", "Within current filters."),
    ("Trading Days", "DISTINCTCOUNT(fact_sales[day])", "Observed activity dates."),
    ("Sales per Day", "DIVIDE([Net Revenue],[Trading Days])", "Active days only."),
    (
        "Market Share",
        "DIVIDE([Gross Sales],CALCULATE([Gross Sales],REMOVEFILTERS(dim_country)))",
        "Gross weight across markets.",
    ),
    (
        "Product Share",
        "DIVIDE([Gross Sales],CALCULATE([Gross Sales],REMOVEFILTERS(dim_product)))",
        "Gross weight across items.",
    ),
    (
        "Running Revenue",
        "CALCULATE([Net Revenue],FILTER(ALLSELECTED(dim_date[day]),dim_date[day]<=MAX(dim_date[day])))",
        "Cumulative within selected dates.",
    ),
]
(root / "measures.dax").write_text(
    "DEFINE\n"
    + "\n".join(f"  // {d}\n  MEASURE fact_sales[{n}] = {e}" for n, e, d in calc)
    + '\nEVALUATE ROW("Revenue", [Net Revenue])\n',
    encoding="utf8",
)
tables = []
rels = []
types = {
    "int64": "Int64.Type",
    "string": "type text",
    "dateTime": "type date",
    "double": "type number",
}
for name, key in [
    ("fact_sales", None),
    ("dim_date", "day"),
    ("dim_customer", "customer"),
    ("dim_product", "sku"),
    ("dim_country", "country_id"),
]:
    cols = []
    with (data / (name + ".csv")).open(encoding="utf8") as f:
        for k in next(csv.reader(f)):
            typ = (
                "string"
                if k in ("invoice", "sku", "country", "product", "kind")
                else "dateTime"
                if k in ("day", "month", "first_order")
                else "double"
                if k == "price"
                else "int64"
            )
            cols.append(dict(name=k, sourceColumn=k, dataType=typ, summarizeBy="none"))
    cast = ", ".join(
        '{"' + v["name"] + '", ' + types[v["dataType"]] + "}" for v in cols
    )
    m = f'''let
    Raw = Csv.Document(File.Contents("{local_path}\\{name}.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{{cast}}}, "en-US")
in Typed'''
    if name in ("fact_sales", "dim_product"):
        m = m.replace(
            "in Typed",
            ',\n    Keyed = Table.AddColumn(Typed, "sku_key", each Binary.ToText(Text.ToBinary([sku]),BinaryEncoding.Hex), type text)\nin Keyed',
        )
        cols.append(
            dict(
                name="sku_key", sourceColumn="sku_key", dataType="string", isHidden=True
            )
        )
        if key:
            key = "sku_key"
    (root / (name + ".pq")).write_text(m, encoding="utf8")
    table = dict(
        name=name,
        columns=cols,
        partitions=[
            dict(
                name=name,
                mode="import",
                source=dict(type="m", expression=m.splitlines()),
            )
        ],
    )
    if key:
        rels.append(
            dict(
                name=str(uuid4()),
                fromTable="fact_sales",
                fromColumn=key,
                toTable=name,
                toColumn=key,
            )
        )
    else:
        table["measures"] = [
            dict(
                name=n,
                expression=e,
                description=d,
                formatString="0.00%" if n.endswith(("Rate", "Share")) else "#,0.00",
            )
            for n, e, d in calc
        ]
    tables.append(table)
write(
    model / "model.bim",
    dict(
        compatibilityLevel=1550,
        model=dict(
            culture="en-US",
            defaultPowerBIDataSourceVersion="powerBI_V3",
            tables=tables,
            relationships=rels,
        ),
    ),
)


