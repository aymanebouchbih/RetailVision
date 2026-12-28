"""Generate a separate, aggregate-only Power BI Desktop project for publication."""

import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

root = Path(__file__).resolve().parent
source = root.parent / "data" / "export"
out = root.parent / ".local" / "modern"
report = out / "RetailVision-Public.Report"
model = out / "RetailVision-Public.SemanticModel"


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf8")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


with (source / "dim_country.csv").open(encoding="utf8") as f:
    countries = {r["country_id"]: r["country"] for r in csv.DictReader(f)}

totals = defaultdict(lambda: [Decimal(0), Decimal(0)])
with (source / "fact_sales.csv").open(encoding="utf8", newline="") as f:
    for r in csv.DictReader(f):
        amount = Decimal(r["price"]) * int(r["qty"])
        key = (r["day"][:7], countries[r["country_id"]])
        totals[key][0] += max(amount, 0)
        totals[key][1] += amount

rows = [
    "{" + f"{json.dumps(month)}, {json.dumps(market)}, {gross}, {net}" + "}"
    for (month, market), (gross, net) in sorted(totals.items())
]
m = (
    "#table(type table [Month = text, Market = text, GrossGBP = number, NetGBP = number], {"
    + ",\n".join(rows)
    + "})"
)
table = {
    "name": "Revenue",
    "columns": [
        dict(name=k, sourceColumn=k, dataType=t, summarizeBy="none")
        for k, t in [
            ("Month", "string"),
            ("Market", "string"),
            ("GrossGBP", "double"),
            ("NetGBP", "double"),
        ]
    ],
    "measures": [
        dict(name=name, expression=f"SUM(Revenue[{column}])", formatString="£#,0.00")
        for name, column in [("Gross Sales", "GrossGBP"), ("Net Revenue", "NetGBP")]
    ],
    "partitions": [
        dict(
            name="Revenue",
            mode="import",
            source=dict(type="m", expression=m.splitlines()),
        )
    ],
}

table["measures"].extend(
    [
        {
            "name": "Credits",
            "expression": "[Gross Sales] - [Net Revenue]",
            "formatString": "£#,0.00",
        },
        {
            "name": "Credit Rate",
            "expression": "DIVIDE([Credits], [Gross Sales])",
            "formatString": "0.00%",
        },
    ]
)
write(
    model / "model.bim",
    dict(
        compatibilityLevel=1550,
        model=dict(
            culture="en-US",
            defaultPowerBIDataSourceVersion="powerBI_V3",
            tables=[table],
        ),
    ),
)
write(model / "definition.pbism", {"version": "1.0", "settings": {}})
write(
    out / "RetailVision-Public.pbip",
    dict(
        version="1.0",
        artifacts=[{"report": {"path": report.name}}],
        settings={"enableAutoRecovery": True},
    ),
)
write(
    report / "definition.pbir",
    dict(version="4.0", datasetReference={"byPath": {"path": "../" + model.name}}),
)
original = root / "RetailVision.Report" / "definition"
definition = report / "definition"
for file in ["report.json", "version.json", "pages/pages.json"]:
    write(definition / file, read(original / file))
page_file = next(original.glob("pages/*/page.json"))
page = read(page_file)
folder = definition / page_file.parent.relative_to(original)
ink = "#142039"
indigo = "#5849DF"
teal = "#008875"
rose = "#BE4265"
white = "#FFFFFF"


def lit(value):
    if isinstance(value, bool):
        v = str(value).lower()
    elif isinstance(value, int):
        v = str(value) + "D"
    else:
        v = "'" + str(value).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}


def color(hex_code):
    return {"solid": {"color": lit(hex_code)}}


def props(**kw):
    return [{"properties": kw}]


page.update(
    displayName="Pilotage commercial",
    width=1440,
    height=810,
    objects={"background": props(color=color("#F1F3FA"), transparency=lit(0))},
)
write(folder / "page.json", page)
ids = ["3a50579e0bed7138c0b9", "2a4871e088356b060408"] + [
    f"ac{i:018x}" for i in range(3, 16)
]
schema = next(original.glob("pages/*/visuals/*/visual.json"))
schema = read(schema)["$schema"]


def field(name):
    kind = "Column" if name in ("Market", "Month") else "Measure"
    return {
        kind: {"Expression": {"SourceRef": {"Entity": "Revenue"}}, "Property": name}
    }


def visual(i, kind, rect, title, roles=None, objects=None, bg=white, sort=None):
    x, y, w, h = rect
    style = {
        "background": props(show=lit(True), color=color(bg), transparency=lit(0)),
        "border": props(
            show=lit(True),
            color=color(bg if bg != white else "#E1E5F0"),
            radius=lit(16),
        ),
        "title": props(
            show=lit(bool(title)),
            text=lit(title),
            fontColor=color(white if bg != white else ink),
            fontSize=lit(13),
            fontFamily=lit("Segoe UI Semibold"),
        ),
        "visualHeader": props(show=lit(False)),
    }
    body = dict(
        visualType=kind,
        visualContainerObjects=style,
        objects=objects or {},
        drillFilterOtherVisuals=True,
    )
    if roles:
        state = {}
        for role, fields in roles.items():
            state[role] = {
                "projections": [
                    dict(
                        field=field(name),
                        queryRef="Revenue." + name,
                        nativeQueryRef=name,
                        active=True,
                    )
                    for name in fields
                ]
            }
        body["query"] = {"queryState": state}
        if sort:
            body["query"]["sortDefinition"] = {
                "sort": [dict(field=field(sort[0]), direction=sort[1])]
            }
    name = ids[i]
    container = {
        "$schema": schema,
        "name": name,
        "position": dict(x=x, y=y, z=i, width=w, height=h, tabOrder=i),
        "visual": body,
    }
    write(folder / "visuals" / name / "visual.json", container)


def text_box(i, rect, content, size, fg, bg):
    run = {
        "value": content,
        "textStyle": {
            "fontFamily": "Segoe UI Semibold",
            "fontSize": f"{size}pt",
            "color": fg,
        },
    }
    visual(
        i,
        "textbox",
        rect,
        "",
        objects={"general": props(paragraphs=[{"textRuns": [run]}])},
        bg=bg,
    )


text_box(
    2,
    (26, 20, 1040, 72),
    "  RetailVision    /    Performance commerciale",
    24,
    white,
    ink,
)
visual(
    3,
    "slicer",
    (1082, 20, 332, 72),
    "Marché",
    {"Values": ["Market"]},
    {"data": props(mode=lit("Dropdown")), "header": props(show=lit(False))},
)
for i, (name, title, fg, bg) in enumerate(
    [
        ("Net Revenue", "Chiffre d’affaires net", white, indigo),
        ("Gross Sales", "Ventes brutes", ink, white),
        ("Credits", "Avoirs", rose, white),
        ("Credit Rate", "Taux d’avoirs", teal, white),
    ]
):
    visual(
        i + 4,
        "card",
        (26 + i * 351, 108, 335, 128),
        title,
        {"Values": [name]},
        {
            "labels": props(
                color=color(fg),
                fontSize=lit(29),
                labelDisplayUnits=lit(1),
                labelPrecision=lit(2),
            ),
            "categoryLabels": props(show=lit(False)),
        },
        bg,
    )


def chart(tint):
    return {
        "dataPoint": props(defaultColor=color(tint)),
        "categoryAxis": props(
            showAxisTitle=lit(False), labelColor=color("#4F5E78"), fontSize=lit(10)
        ),
        "valueAxis": props(
            showAxisTitle=lit(False),
            labelColor=color("#4F5E78"),
            gridlineColor=color("#E3E7F1"),
        ),
        "legend": props(show=lit(False)),
    }


line_style = chart(indigo)
line_style["shapes"] = props(strokeWidth=lit(4), showMarker=lit(True))
visual(
    1,
    "lineChart",
    (26, 254, 864, 286),
    "Évolution du chiffre d’affaires net  ·  GBP",
    {"Category": ["Month"], "Y": ["Net Revenue"]},
    line_style,
    sort=("Month", "Ascending"),
)
visual(
    0,
    "clusteredBarChart",
    (908, 254, 506, 482),
    "Classement des marchés  ·  GBP",
    {"Category": ["Market"], "Y": ["Net Revenue"]},
    {**chart(indigo), "labels": props(show=lit(True), fontSize=lit(10))},
    sort=("Net Revenue", "Descending"),
)
visual(
    8,
    "clusteredColumnChart",
    (26, 556, 864, 180),
    "Avoirs mensuels  ·  GBP",
    {"Category": ["Month"], "Y": ["Credits"]},
    chart(teal),
    sort=("Month", "Ascending"),
)
text_box(
    9,
    (26, 752, 1388, 44),
    "  UCI Online Retail     •     Déc. 2010 – 9 déc. 2011     •     Dernier mois incomplet     /     Aymane Bouchbih",
    12,
    "#D1DCFF",
    ink,
)
print(len(rows), "market-months, net GBP", sum(v[1] for v in totals.values()))
