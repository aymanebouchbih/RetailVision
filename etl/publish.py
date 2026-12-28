"""Export consistent BI tables, notebook metrics and narrative from one snapshot."""

import json
import re
from pathlib import Path

from sqlalchemy import text

from backend.main import metrics, queries, rows
from etl.run import db


def french(report):
    body, citation = report.split("Source :")
    body = re.sub(r"(?<=\d),(?=\d{3}\b)", " ", body)
    body = re.sub(r"(?<=\d)\.(?=\d)", ",", body)
    return (
        body.replace("United Kingdom", "Le Royaume-Uni").replace(
            "Netherlands", "les Pays-Bas"
        )
        + "Source :"
        + citation
    )


out = Path("data/export")
out.mkdir(exist_ok=True)
with db.begin() as c:
    c.exec_driver_sql("set transaction isolation level repeatable read")
    c.execute(text(queries[0]))
    for table in [
        "fact_sales",
        "dim_date",
        "dim_customer",
        "dim_country",
        "dim_product",
    ]:
        with (
            (out / (table + ".csv")).open("wb") as f,
            c.connection.driver_connection.cursor().copy(
                f"COPY analytics.{table} TO STDOUT CSV HEADER"
            ) as cp,
        ):
            for chunk in cp:
                f.write(chunk)
    results = {}
    for i in [2, 5, 6, 7, 9, 11, 13, 19, 29, 30]:
        results[i] = rows(c, queries[i])
        print(i, len(results[i]), flush=True)
    m = rows(c, "select " + metrics + " from s")[0]
    results[0] = [m]
    (out / "analysis.json").write_text(
        json.dumps(results, default=str), encoding="utf8"
    )
    print(m, flush=True)
    lead = results[6][0]
    repeat = results[13][0]
    champion = sum(r["segment"] == "Champions" for r in results[7])
    index = next(i for i, r in enumerate(results[5], 1) if r["pareto_pct"] >= 80)
    peak = max(results[2][:-1], key=lambda r: r["revenue"])
    base = results[9][1]
    report = f"""# RetailVision | Bilan commercial
Aymane Bouchbih · UCI Online Retail · 01/12/2010 – 09/12/2011 inclus (dernier jour partiel)

## Synthèse

Les {m["orders"]:,} factures positives représentent {m["gross"]:,.2f} £ de ventes brutes.
Les avoirs de {m["credits"]:,.2f} £ ramènent le chiffre d’affaires net à **{m["revenue"]:,.2f} £**.
Le panier brut moyen de {m["basket"]:,.2f} £ inclut les frais facturés et les commandes anonymes.
Les coûts sont inconnus. Aucune marge ne peut être déduite.

## Décisions proposées

1. **Planifier la capacité.** Le pic des mois complets est {str(peak["month"])[:7]} avec {peak["revenue"]:,.2f} £ nets. Dimensionner la préparation de commandes en amont et suivre les délais. Un seul cycle annuel ne permet pas de confirmer une saisonnalité durable.
2. **Prioriser le catalogue.** {index} références sur {len(results[5])} concentrent 80 % du brut. Distinguer les codes de service des articles physiques avant toute décision de réassort. Vérifier chaque semaine la disponibilité des références physiques dominantes.
3. **Limiter la dépendance.** {lead["country"]} représente {100 * lead["revenue"] / m["revenue"]:.1f} % du net. Étudier le deuxième marché, {results[6][1]["country"]}, avant de financer une extension. Il manque les coûts logistiques pour estimer sa rentabilité.
4. **Fidéliser.** Parmi {repeat["buyers"]} acheteurs identifiés, {repeat["repeat_pct"]} % ont plusieurs factures positives et {champion} appartiennent au segment Champions. Dans la cohorte de décembre 2010, {base["active"]} sur {base["n"]} rachètent en janvier ({base["retention"]} %). Tester une relance après le premier achat et comparer la rétention à un groupe témoin.
5. **Examiner les avoirs.** Ils représentent {m["rate"]} % du brut. Rapprocher les principales contrepassations des commandes originales avant de conclure à un défaut produit. Le fichier ne fournit pas de motif fiable.

## Périmètre et limites

{results[30][0]["lines"]:,} lignes retenues après rejet prioritaire des doublons exacts puis des prix non positifs. Les répétitions identiques peuvent correspondre à de vraies lignes. L’identifiant client absent limite les analyses individuelles. Le premier achat observé peut être antérieur à la fenêtre dans la réalité. Décembre 2011 est tronqué, toute comparaison mensuelle brute serait trompeuse.

Source : D. Chen, Online Retail, UCI Machine Learning Repository, CC BY 4.0, https://doi.org/10.24432/C5BW33. Transformation et analyse par Aymane Bouchbih.
"""
    Path("reports/analyse.md").write_text(french(report), encoding="utf8")
