"""Series and month-range arguments shared by all reports."""
from datetime import date


def add_series_args(p):
    p.add_argument("--commodity", type=int, required=True, help="source commodity_id")
    p.add_argument("--unit", required=True, help="e.g. '100 KG', 'KG', 'L'")
    p.add_argument("--pricetype", default="Retail")
    p.add_argument("--currency", default="ETB")
    p.add_argument("--flags", nargs="+", default=["actual"])
    p.add_argument("--start", type=date.fromisoformat, default=date(2025, 1, 1))
    p.add_argument("--end", type=date.fromisoformat, default=date(2025, 12, 1))


def params(a, **extra):
    if a.start > a.end:
        raise SystemExit("--start must not be after --end")
    return dict(commodity=a.commodity, unit=a.unit, pricetype=a.pricetype,
                currency=a.currency, flags=a.flags,
                start=a.start.replace(day=1), end=a.end.replace(day=1), **extra)


SERIES_SQL = """series_monthly(%(commodity)s, %(unit)s, %(pricetype)s, %(currency)s,
                             %(flags)s::text[], %(start)s, %(end)s)"""
