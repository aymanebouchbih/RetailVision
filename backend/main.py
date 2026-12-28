import csv
import io
from datetime import date, timedelta
from decimal import Decimal
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Literal

import xlsxwriter
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import text

from etl.run import db

app = FastAPI(title="RetailVision", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET"],
)
queries = Path("sql/business.sql").read_text().split(";")
Page = Literal[
    "Overview",
    "Sales",
    "Products",
    "Customers",
    "Geography",
    "Retention",
    "Cancellations",
    "Quality",
    "Reports",
]
sets = {
    "Overview": [5, 6],
    "Sales": [3, 4],
    "Products": [5],
    "Customers": [7, 8, 13],
    "Geography": [6],
    "Retention": [9, 10, 13],
    "Cancellations": [11, 12],
    "Quality": [29, 30],
    "Reports": [5, 6, 13],
}
metrics = """sum(net) revenue,count(distinct invoice) filter(where qty>0) orders,
count(distinct customer) filter(where qty>0) customers,
round(sum(gross)/nullif(count(distinct invoice) filter(where qty>0),0),2) basket,
sum(gross) gross,sum(credits) credits,round(100*sum(credits)/nullif(sum(gross),0),2) rate,
sum(greatest(qty,0)) units,count(distinct invoice) filter(where kind='cancellation') cancellations"""


class Dashboard(BaseModel):
    current: dict
    previous: dict | None
    trend: list[dict]
    prior: list[dict]
    tables: dict[str, list[dict]]
    partial: bool


def rows(c, sql, **params):
    return [
        {k: float(v) if isinstance(v, Decimal) else v for k, v in row.items()}
        for row in c.execute(text(sql), params).mappings()
    ]


@app.get("/meta")
def meta():
    with db.connect() as c:
        return dict(
            **rows(c, "select min(day) start,max(day) finish from analytics.dim_date")[
                0
            ],
            markets=c.execute(
                text("select country from analytics.dim_country order by country")
            )
            .scalars()
            .all(),
        )


def scope(c, start, end, country, sku):
    lo, hi = c.exec_driver_sql("select min(day),max(day) from analytics.dim_date").one()
    if not lo <= start <= end <= hi:
        raise HTTPException(422, "Dates outside the observed period")
    days = (end - start).days + 1
    before = start - timedelta(days=days)
    c.exec_driver_sql("set local jit=off")
    c.execute(
        text("""create temporary table scoped on commit drop as
        select * from analytics.sales where day between :a and :b
        and (:country='' or country=:country) and (:sku='' or sku=:sku)"""),
        dict(a=before, b=end, country=country, sku=sku),
    )
    c.exec_driver_sql(
        f"create or replace temporary view s as select * from scoped where day >= date '{start}'"
    )
    return before >= lo and end < hi, end == hi


@app.get("/dashboard", response_model=Dashboard)
def dashboard(page: Page, start: date, end: date, country: str = "", sku: str = ""):
    # A new committed load invalidates old cache keys. Always read the run log live.
    if page == "Quality":
        return calculate(page, start, end, country, sku)
    with db.connect() as c:
        version = c.scalar(
            text("select max(finished) from raw.runs where status='loaded'")
        )
    return snapshot(version, page, start, end, country, sku)


@lru_cache(maxsize=12)
def snapshot(version, page, start, end, country, sku):
    return calculate(page, start, end, country, sku)


def calculate(page, start, end, country, sku):
    with db.begin() as c:
        compare, partial = scope(c, start, end, country, sku)
        step = max(1, ((end - start).days + 30) // 31)

        def series(a, b):
            return rows(
                c,
                f"""select :a + ((day-:a)/{step})*{step} bucket,{metrics} from scoped
            where day between :a and :b group by 1 order by 1""",
                a=a,
                b=b,
            )

        tables = {}
        for i in sets[page]:
            sql = queries[i]
            if page in ("Overview", "Reports") and i == 5:
                sql += " limit 5"
            tables[str(i)] = rows(c, sql)
        if page == "Quality":
            tables["runs"] = rows(
                c,
                "select id,started,status,loaded,finished from raw.runs order by id desc limit 50",
            )
            tables["raw"] = rows(
                c,
                """select count(*) source_rows,count(*) filter(where customer is null) missing_customer,
             count(*) filter(where description is null) missing_description,count(*) filter(where qty<0) negative_qty,
             count(*) filter(where price<=0) nonpositive_price,count(*) filter(where duplicate) duplicates from raw.lines""",
            )
        return dict(
            current=rows(c, f"select {metrics} from s")[0],
            partial=partial,
            tables=tables,
            previous=rows(c, f"select {metrics} from scoped where day<:a", a=start)[0]
            if compare
            else None,
            trend=series(start, end),
            prior=series(
                start - (end - start) - timedelta(days=1), start - timedelta(days=1)
            )
            if compare
            else [],
        )


@app.get("/export/{fmt}")
def export(
    fmt: Literal["csv", "xlsx", "pdf"],
    start: date,
    end: date,
    country: str = "",
    sku: str = "",
):
    with db.begin() as c:
        _, partial = scope(c, start, end, country, sku)
        data = rows(c, "select day," + metrics + " from s group by day order by day")
        if not data:
            raise HTTPException(404, "No transactions")
        summary = rows(c, "select " + metrics + " from s")[0]
        markets = rows(c, queries[6])
        product = rows(c, queries[5] + " limit 1")[0]
    out = BytesIO()
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=data[0])
        writer.writeheader()
        writer.writerows(data)
        out.write(buf.getvalue().encode("utf-8-sig"))
    elif fmt == "xlsx":
        with xlsxwriter.Workbook(
            out,
            {
                "in_memory": True,
                "default_date_format": "yyyy-mm-dd",
                "strings_to_formulas": False,
            },
        ) as book:
            for name, items in [
                ("Summary GBP", [summary]),
                ("Daily GBP", data),
                ("Markets", markets),
            ]:
                sheet = book.add_worksheet(name)
                sheet.add_table(
                    0,
                    0,
                    len(items),
                    len(items[0]) - 1,
                    {
                        "columns": [{"header": k} for k in items[0]],
                        "data": [list(r.values()) for r in items],
                    },
                )
                sheet.freeze_panes(1, 0)
                sheet.set_column(0, len(items[0]) - 1, 22)
    else:
        from reportlab.pdfgen.canvas import Canvas

        pdf = Canvas(out)
        pdf.setFillColorRGB(0.28, 0.24, 0.82)
        pdf.setFont("Helvetica-Bold", 23)
        pdf.drawString(44, 770, "RetailVision    /    Business review")
        pdf.setFillColorRGB(0.1, 0.12, 0.22)
        pdf.setFont("Helvetica", 12)
        for i, line in enumerate(
            [
                f"{start}  -  {end}   |   {country or 'Global'}   |   {sku or 'All products'}   |   GBP",
                "Partial last day" if partial else "Observed dates",
                "",
                *[
                    f"{k.title()}    {v:,.2f}"
                    if v is not None
                    else f"{k.title()}    n/a"
                    for k, v in summary.items()
                ],
                "",
                f"Check billing and availability for {product['sku']} ({product['share_pct']}% of gross sales).",
                f"Check market dependence on {markets[0]['country']} (highest net revenue).",
                "",
                "UCI Online Retail - D. Chen - CC BY 4.0    /    Aymane Bouchbih",
            ]
        ):
            pdf.drawString(44, 720 - 30 * i, line)
        pdf.save()
    return Response(
        out.getvalue(),
        media_type={
            "pdf": "application/pdf",
            "csv": "text/csv",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        }[fmt],
        headers={
            "Content-Disposition": f'attachment; filename="retailvision-{start}-{end}.{fmt}"'
        },
    )
