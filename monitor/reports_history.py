"""Member 3: price history and market comparison."""
from .db import connect
from .output import show
from .series import SERIES_SQL, add_series_args, params

MONTHS = """WITH RECURSIVE months(month) AS (
    SELECT %(start)s::date
    UNION ALL
    SELECT (month + interval '1 month')::date FROM months WHERE month < %(end)s
)"""

HISTORY = MONTHS + f""",
s AS (SELECT * FROM {SERIES_SQL} WHERE market_id = %(market)s)
SELECT mo.month, s.price, s.flags, s.observation_ids,
       CASE WHEN s.price IS NULL THEN 'missing' ELSE 'ok' END AS status
FROM months mo LEFT JOIN s USING (month)
ORDER BY mo.month"""

MATCHED = f"""WITH s AS (SELECT * FROM {SERIES_SQL})
SELECT a.month, a.price AS price_first, b.price AS price_second,
       a.price - b.price AS difference,
       a.flags AS flags_first, b.flags AS flags_second,
       a.observation_ids AS ids_first, b.observation_ids AS ids_second
FROM s a JOIN s b ON a.month = b.month
WHERE a.market_id = %(first)s AND b.market_id = %(second)s
ORDER BY a.month"""

EXCLUDED = MONTHS + f""",
s AS (SELECT * FROM {SERIES_SQL}),
excluded AS (
    SELECT month FROM months
    EXCEPT
    SELECT a.month FROM s a JOIN s b ON a.month = b.month
    WHERE a.market_id = %(first)s AND b.market_id = %(second)s
)
SELECT month FROM excluded ORDER BY month"""


def history(conn, p):
    return conn.execute(HISTORY, p).fetchall()


def compare(conn, p):
    return conn.execute(MATCHED, p).fetchall(), conn.execute(EXCLUDED, p).fetchall()


def _history(a):
    with connect() as conn:
        show(history(conn, params(a, market=a.market)))


def _compare(a):
    if a.first == a.second:
        raise SystemExit("choose two different markets")
    with connect() as conn:
        matched, excluded = compare(conn, params(a, first=a.first, second=a.second))
    show(matched)
    print("\nExcluded months:")
    show(excluded)
    print(f"Matched months: {len(matched)}")


def register(sub):
    p = sub.add_parser("history", help="price history of one market")
    add_series_args(p)
    p.add_argument("--market", type=int, required=True)
    p.set_defaults(func=_history)
    p = sub.add_parser("compare", help="first market price minus second")
    add_series_args(p)
    p.add_argument("--first", type=int, required=True)
    p.add_argument("--second", type=int, required=True)
    p.set_defaults(func=_compare)
