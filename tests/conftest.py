"""Member 1: each test run builds a throwaway database. Run as a PostgreSQL superuser."""
import os
import pathlib

import psycopg
import pytest
from psycopg.rows import dict_row

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = "price_monitor_test"

MARKETS = """market_id,market,countryiso3,admin1,admin2,latitude,longitude
1,Alpha,ETH,R1,Z1,9,38
2,Beta,ETH,R1,Z1,,
3,Gamma,ETH,R1,Z2,8,39
"""
HEADER = "date,market,market_id,category,commodity,commodity_id,unit,priceflag,pricetype,currency,price,usdprice\n"


def price_row(month, market_id, price, flag="actual"):
    name = {1: "Alpha", 2: "Beta", 3: "Gamma"}[market_id]
    return f"2025-{month:02d}-15,{name},{market_id},cereals,Maize,1,100 KG,{flag},Retail,ETB,{price},\n"


# Alpha has no March; Beta has only Jan and Mar.
ROWS = [price_row(1, 1, 100), price_row(2, 1, 120), price_row(4, 1, 200),
        price_row(1, 2, 90), price_row(3, 2, 95)]


def open_db(**kw):
    return psycopg.connect(dbname=DB, row_factory=dict_row, **kw)


@pytest.fixture
def files(tmp_path):
    markets, prices = tmp_path / "m.csv", tmp_path / "p.csv"
    markets.write_text(MARKETS)
    prices.write_text(HEADER + "".join(ROWS))
    return markets, prices


@pytest.fixture
def db(files):
    with psycopg.connect(dbname="postgres", autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {DB} WITH (FORCE)")
        admin.execute(f"CREATE DATABASE {DB}")
    with open_db(autocommit=True) as conn:
        for f in sorted((ROOT / "sql").glob("*.sql")):
            conn.execute(f.read_text())
        from monitor.importer import import_files
        import_files(conn, *files)
        yield conn
