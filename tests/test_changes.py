"""Member 4: no comparison across a gap; zero-coverage markets."""
from datetime import date
from decimal import Decimal

from monitor.reports_changes import changes, coverage

P = dict(commodity=1, unit="100 KG", pricetype="Retail", currency="ETB", flags=["actual"],
         start=date(2025, 1, 1), end=date(2025, 4, 1), markets=None)


def test_gap_not_compared(db):
    rows = changes(db, P | {"threshold": Decimal(10)})
    # Alpha Feb to Apr jumps 67% but March is missing
    assert [(r["market"], r["month"].month) for r in rows] == [("Alpha", 2)]


def test_threshold_is_inclusive(db):
    assert len(changes(db, P | {"threshold": Decimal(20)})) == 1
    assert changes(db, P | {"threshold": Decimal("20.01")}) == []


def test_zero_coverage_market_listed(db):
    rows = coverage(db, P | {"admin1": "R1", "admin2": None})
    assert {r["market"]: r["months_with_price"] for r in rows} == {"Alpha": 3, "Beta": 2, "Gamma": 0}
