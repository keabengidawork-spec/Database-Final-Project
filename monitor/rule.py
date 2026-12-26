"""Member 4: group rule, Section B Group 4 (haricot beans, Yabelo and Aleta Wondo).

Report the later month when the same market is at least 20% more expensive than
the other in two consecutive months. Base: the cheaper price. All four prices
must be present and positive. Part of the market comparison report.
"""
from .db import connect
from .output import show
from .series import SERIES_SQL, add_series_args, params

RULE = f"""WITH s AS (SELECT * FROM {SERIES_SQL}),
pair AS (
    SELECT a.month, a.price AS p1, b.price AS p2, a.flags AS f1, b.flags AS f2,
           a.observation_ids AS ids1, b.observation_ids AS ids2,
           CASE WHEN a.price * 100 >= b.price * 120 THEN %(first)s::int
                WHEN b.price * 100 >= a.price * 120 THEN %(second)s::int
           END AS dearer
    FROM s a JOIN s b USING (month)
    WHERE a.market_id = %(first)s AND b.market_id = %(second)s
      AND a.price > 0 AND b.price > 0
)
SELECT k.market AS dearer_market,
       prev.month AS earlier_month, prev.p1 AS earlier_first, prev.p2 AS earlier_second,
       round(100 * abs(prev.p1 - prev.p2) / least(prev.p1, prev.p2), 2) AS earlier_pct,
       cur.month AS later_month, cur.p1 AS later_first, cur.p2 AS later_second,
       round(100 * abs(cur.p1 - cur.p2) / least(cur.p1, cur.p2), 2) AS later_pct,
       prev.f1 || ' / ' || prev.f2 AS earlier_flags, cur.f1 || ' / ' || cur.f2 AS later_flags,
       prev.ids1 || ',' || prev.ids2 AS earlier_ids, cur.ids1 || ',' || cur.ids2 AS later_ids
FROM pair cur
JOIN pair prev ON prev.month = (cur.month - interval '1 month')::date
              AND prev.dearer = cur.dearer
JOIN market k ON k.market_id = cur.dearer
ORDER BY cur.month"""


def rule(conn, p):
    return conn.execute(RULE, p).fetchall()


def _ids(conn):
    """Source IDs of the assigned commodity and markets."""
    cid = conn.execute("SELECT commodity_id AS id FROM commodity WHERE commodity = %s",
                       ("Beans (haricot)",)).fetchone()
    markets = [conn.execute("SELECT market_id AS id FROM market WHERE market = %s", (n,)).fetchone()
               for n in ("Yabelo", "Aleta Wondo")]
    if not cid or not all(markets):
        raise SystemExit("assigned commodity or market not found; run the import first")
    return cid["id"], markets[0]["id"], markets[1]["id"]


def _run(a):
    with connect() as conn:
        a.commodity, first, second = _ids(conn)
        print(f"first = Yabelo ({first}), second = Aleta Wondo ({second})")
        show(rule(conn, params(a, first=first, second=second)))


def register(sub):
    p = sub.add_parser("rule", help="group rule: 20%% gap held for two months")
    add_series_args(p)
    for action in p._actions:  # assigned values are the defaults
        if action.dest in ("commodity", "unit"):
            action.required = False
    p.set_defaults(func=_run, unit="100 KG")
