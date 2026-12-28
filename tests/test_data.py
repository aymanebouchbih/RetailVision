import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.main import app, db, queries, sets
from etl.run import expected

client = TestClient(app)


def test_source():
    archive = Path("data/raw/retail.zip")
    if not archive.exists():
        pytest.skip("Manual workbook")
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected


def test_grain():
    with db.connect() as c:
        raw = c.exec_driver_sql("""select count(*),count(*) filter(where not duplicate and price>0 and qty<>0),
            sum(qty*price) filter(where not duplicate and price>0) from raw.lines""").one()
        fact = c.exec_driver_sql(
            "select count(*),count(distinct line_id),sum(net),sum(gross)-sum(credits) from analytics.sales"
        ).one()
        assert raw[0] == 541909 and raw[1] == fact[0] == fact[1]
        assert raw[2] == fact[2] == fact[3]
        assert not c.scalar(
            text(
                "select count(*) from raw.lines join analytics.sales using(line_id) where duplicate"
            )
        )


def test_queries():
    with db.connect() as c:
        c.execute(text(queries[0]))
        for i in range(1, 31):
            result = c.execute(text(queries[i]))
            assert result.first() is not None, i


def test_bounds():
    assert (
        client.get("/dashboard?page=Sales&start=2011-12-01&end=2010-12-01").status_code
        == 422
    )


@pytest.mark.parametrize("page", sets)
def test_page(page):
    res = client.get(
        "/dashboard",
        params=dict(page=page, start="2011-10-01", end="2011-10-31", country="France"),
    )
    assert res.status_code == 200
    d = res.json()
    assert d["current"]["revenue"] == pytest.approx(
        sum(r["revenue"] for r in d["trend"])
    )
    assert d["previous"] is not None


@pytest.mark.parametrize(
    "fmt,magic", [("pdf", b"%PDF"), ("xlsx", b"PK"), ("csv", b"\xef\xbb\xbfday")]
)
def test_export(fmt, magic):
    res = client.get(f"/export/{fmt}?start=2011-11-01&end=2011-11-30&country=Germany")
    assert res.content.startswith(magic)


def test_last_day_and_cache():
    from backend.main import snapshot

    url = "/dashboard?page=Sales&start=2011-12-09&end=2011-12-09"
    data = client.get(url).json()
    assert data["partial"] and data["previous"] is None
    hits = snapshot.cache_info().hits
    assert client.get(url).json() == data
    assert snapshot.cache_info().hits == hits + 1


def test_empty_scope():
    res = client.get(
        "/dashboard?page=Products&start=2011-10-01&end=2011-10-31&sku=__absent__"
    )
    assert res.status_code == 200
    assert res.json()["current"]["revenue"] is None


def test_cohorts_and_pareto():
    params = {"country": "France", "start": "2011-09-01", "end": "2011-11-30"}
    cohorts = client.get("/dashboard", params={**params, "page": "Retention"}).json()[
        "tables"
    ]["9"]
    assert cohorts and all(0 <= r["retention"] <= 100 for r in cohorts)
    assert all(r["retention"] == 100 for r in cohorts if r["cohort"] == r["month"])
    items = client.get("/dashboard", params={**params, "page": "Products"}).json()[
        "tables"
    ]["5"]
    curve = [r["pareto_pct"] for r in items]
    assert curve == sorted(curve) and curve[-1] == 100
