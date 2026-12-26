"""Member 4: large changes and coverage."""
from decimal import Decimal

from .db import connect
from .output import show
from .series import SERIES_SQL, add_series_args, params

CHANGES = f"""WITH s AS (SELECT * FROM {SERIES_SQL}),
w AS (
    SELECT market_id, month, price, flags, observation_ids,
           lag(month) OVER win AS prev_month, lag(price) OVER win AS prev_price,
           lag(flags) OVER win AS prev_flags, lag(observation_ids) OVER win AS prev_ids
    FROM s
    WINDOW win AS (PARTITION BY market_id ORDER BY month)
)
SELECT k.market, w.prev_month, w.prev_price, w.month, w.price,
       w.price - w.prev_price AS change,
       round(100 * (w.price - w.prev_price) / w.prev_price, 2) AS pct,
       w.prev_flags, w.flags, w.prev_ids, w.observation_ids
FROM w JOIN market k USING (market_id)
WHERE w.prev_month = (w.month - interval '1 month')::date
  AND w.prev_price > 0
  AND abs(w.price - w.prev_price) * 100 >= %(threshold)s * w.prev_price
  AND (%(markets)s::int[] IS NULL OR w.market_id = ANY (%(markets)s::int[]))
ORDER BY k.market, w.month"""

COVERAGE = f"""WITH s AS (SELECT * FROM {SERIES_SQL})
SELECT k.market_id, k.market,
       count(DISTINCT s.month) AS months_with_price,
       (SELECT string_agg(f.priceflag || '=' || f.months, '; ' ORDER BY f.priceflag)
          FROM (SELECT m.priceflag, count(DISTINCT m.month) AS months
                  FROM monthly_price m
                 WHERE m.market_id = k.market_id AND m.commodity_id = %(commodity)s
                   AND m.unit = %(unit)s AND m.pricetype = %(pricetype)s
                   AND m.currency = %(currency)s AND m.priceflag = ANY (%(flags)s::text[])
                   AND m.month BETWEEN %(start)s AND %(end)s
                 GROUP BY m.priceflag) f) AS months_per_flag
FROM market k LEFT JOIN s USING (market_id)
WHERE (%(admin1)s::text IS NULL OR k.admin1 = %(admin1)s)
  AND (%(admin2)s::text IS NULL OR k.admin2 = %(admin2)s)
  AND (%(markets)s::int[] IS NULL OR k.market_id = ANY (%(markets)s::int[]))
GROUP BY k.market_id, k.market
ORDER BY months_with_price DESC, k.market"""


def changes(conn, p):
    return conn.execute(CHANGES, p).fetchall()


def coverage(conn, p):
    return conn.execute(COVERAGE, p).fetchall()


def _changes(a):
    with connect() as conn:
        print(f"Large change = at least {a.threshold}% either way between consecutive months")
        show(changes(conn, params(a, threshold=a.threshold, markets=a.markets)))


def _coverage(a):
    with connect() as conn:
        show(coverage(conn, params(a, admin1=a.admin1, admin2=a.admin2, markets=a.markets)))


def register(sub):
    p = sub.add_parser("changes", help="large month-to-month changes")
    add_series_args(p)
    p.add_argument("--threshold", type=Decimal, default=Decimal(10), help="percent")
    p.add_argument("--markets", type=int, nargs="+")
    p.set_defaults(func=_changes)
    p = sub.add_parser("coverage", help="months with a price per market")
    add_series_args(p)
    p.add_argument("--admin1")
    p.add_argument("--admin2")
    p.add_argument("--markets", type=int, nargs="+")
    p.set_defaults(func=_coverage)
