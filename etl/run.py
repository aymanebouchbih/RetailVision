"""Atomic full snapshot loader. Run from repository root with python -m etl.run."""
import hashlib
import logging
import os
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

def database_url():
    if "DATABASE_URL" in os.environ:
        return os.environ["DATABASE_URL"]
    password = os.getenv("POSTGRES_PASSWORD")
    if not password and Path(".env").exists():
        password = next((line.partition("=")[2].strip() for line in
                         Path(".env").read_text(encoding="utf8").splitlines()
                         if line.startswith("POSTGRES_PASSWORD=")), None)
    if not password:
        raise RuntimeError("Run python setup_env.py or set POSTGRES_PASSWORD")
    from sqlalchemy import URL
    return URL.create("postgresql+psycopg", username="retail", password=password,
                      host="127.0.0.1", port=55432, database="retail",
                      query={"connect_timeout":"8"})


db = create_engine(database_url(), pool_pre_ping=True)
url = "https://archive.ics.uci.edu/static/public/352/online%2Bretail.zip"
folder = Path("data/raw")
expected = "f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b"


def source():
    folder.mkdir(exist_ok=True, parents=True)
    archive = folder / "retail.zip"
    book = folder / "Online Retail.xlsx"
    if not book.exists():
        if not archive.exists():
            try:
                tmp = archive.with_suffix(".part")
                urlretrieve(url, tmp)
                tmp.replace(archive)
            except OSError as exc:
                raise RuntimeError(f"Manual import: place the UCI workbook at {book}") from exc
        if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
            raise ValueError("Unexpected ZIP. Verify source or supply the original workbook.")
        with ZipFile(archive) as z:
            book.with_suffix(".tmp").write_bytes(z.read(book.name))
            book.with_suffix(".tmp").replace(book)
    return book


def extract(book):
    df = pd.read_excel(book, engine="calamine", dtype={"InvoiceNo": str, "StockCode": str},
                       keep_default_na=False, na_values=[""])
    if list(df) != "InvoiceNo StockCode Description Quantity InvoiceDate UnitPrice CustomerID Country".split():
        raise ValueError("Unexpected columns")
    if len(df) != 541909 or df.drop(columns=["CustomerID","Description"]).isna().any().any():
        raise ValueError("Incomplete UCI snapshot")
    if not np.isfinite(df[["Quantity","UnitPrice"]].to_numpy()).all():
        raise ValueError("Invalid numbers")
    df.CustomerID = df.CustomerID.astype("Int64")
    df.InvoiceDate = pd.to_datetime(df.InvoiceDate)
    df["duplicate"] = df.duplicated()
    df.index += 2
    logging.info("rows=%s duplicates=%s missing=%s", len(df), df.duplicate.sum(), df.isna().sum().to_dict())
    return df


def run():
    logging.basicConfig(level=logging.INFO)
    with db.begin() as c:
        c.exec_driver_sql("""CREATE SCHEMA IF NOT EXISTS raw;
        CREATE TABLE IF NOT EXISTS raw.runs(id serial primary key, started timestamptz default now(),
        finished timestamptz, status text, fingerprint text, loaded int);
        CREATE TABLE IF NOT EXISTS raw.lines(line_id int primary key, invoice text, sku text,
        description text, qty int, ordered_at timestamp, price numeric(18,6), customer int, country text, duplicate boolean)""")
        rid = c.scalar(text("insert into raw.runs(status) values ('running') returning id"))
    try:
        book = source()
        script = Path("sql/warehouse.sql").read_text(encoding="utf8")
        key = hashlib.sha256(book.read_bytes()+script.encode()+Path(__file__).read_bytes()).hexdigest()
        with db.begin() as c:
            c.exec_driver_sql("select pg_advisory_xact_lock(352)")
            last = c.execute(text("select fingerprint,loaded from raw.runs where status='loaded' order by finished desc limit 1")).first()
            if last and last[0] == key and not os.getenv("FORCE_LOAD") and c.scalar(text("select count(*) from analytics.fact_sales")) == last[1]:
                status, count = "unchanged", last[1]
            else:
                df = extract(book)
                c.exec_driver_sql("truncate raw.lines")
                with c.connection.driver_connection.cursor().copy("COPY raw.lines FROM STDIN WITH (FORMAT CSV)") as copy:
                    for i in range(0,len(df),25000):
                        copy.write(df.iloc[i:i+25000].to_csv(header=False,lineterminator="\n"))
                c.exec_driver_sql(script)
                count, unique, total = c.exec_driver_sql("select count(*), count(distinct line_id), sum(net) from analytics.sales").one()
                valid = df.loc[~df.duplicate & (df.UnitPrice>0) & (df.Quantity!=0)]
                if count != unique or count != len(valid) or not np.isclose(float(total), (valid.Quantity*valid.UnitPrice).sum(),rtol=0,atol=.001):
                    raise ValueError("Grain or revenue mismatch")
                status = "loaded"
            c.execute(text("update raw.runs set status=:s, finished=clock_timestamp(),fingerprint=:k,loaded=:n where id=:r"),dict(s=status,k=key,n=count,r=rid))
            logging.info("%s %d lines",status,count)
    except Exception:
        with db.begin() as c:
            c.execute(text("update raw.runs set status='failed', finished=clock_timestamp() where id=:id"),{"id":rid})
        raise


if __name__ == "__main__":
    run()


