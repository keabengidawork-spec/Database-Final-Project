"""Member 3: plan comparison before and after an index. Run as the database owner."""
from datetime import date

from monitor.db import connect

QUERY = """SELECT k.market, m.month, m.price, m.priceflag
FROM monthly_price m JOIN market k USING (market_id)
WHERE m.commodity_id = %s AND m.unit = %s AND m.pricetype = 'Retail' AND m.currency = 'ETB'
  AND m.month BETWEEN %s AND %s
ORDER BY k.market, m.month, m.priceflag"""


def main():
    with connect(autocommit=True) as conn:
        cid = conn.execute("SELECT commodity_id FROM commodity WHERE commodity = 'Maize (white)'").fetchone()["commodity_id"]
        args = (cid, "100 KG", date(2025, 1, 1), date(2025, 12, 1))
        conn.execute("DROP INDEX IF EXISTS monthly_price_series_idx")
        results = []
        for label in ("BEFORE", "AFTER"):
            if label == "AFTER":
                conn.execute("""CREATE INDEX monthly_price_series_idx ON monthly_price
                                (commodity_id, unit, pricetype, currency, month)""")
            conn.execute("ANALYZE monthly_price")
            conn.execute("ANALYZE market")
            print(f"===== {label} =====")
            # psycopg binds on the server; EXPLAIN needs client-side binding
            from psycopg import ClientCursor
            with ClientCursor(conn) as cur:
                cur.execute("EXPLAIN (ANALYZE, BUFFERS) " + QUERY, args)
                for row in cur.fetchall():
                    print(row["QUERY PLAN"])
            results.append(conn.execute(QUERY, args).fetchall())
        print(f"\nRows: {len(results[0])} / {len(results[1])}; identical: {results[0] == results[1]}")


if __name__ == "__main__":
    main()
