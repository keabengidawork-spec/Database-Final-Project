"""Member 3: missing months and excluded months."""
from datetime import date

from monitor.reports_history import compare, history

P = dict(commodity=1, unit="100 KG", pricetype="Retail", currency="ETB", flags=["actual"],
         start=date(2025, 1, 1), end=date(2025, 4, 1))


def test_history_shows_gap_as_null(db):
    rows = history(db, P | {"market": 1})
    assert [r["status"] for r in rows] == ["ok", "ok", "missing", "ok"]
    assert rows[2]["price"] is None


def test_compare(db):
    matched, excluded = compare(db, P | {"first": 1, "second": 2})
    assert [r["difference"] for r in matched] == [10]
    assert [r["month"].month for r in excluded] == [2, 3, 4]
