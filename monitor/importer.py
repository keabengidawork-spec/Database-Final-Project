"""Member 2: repeatable import. Existing observations are never updated."""
import csv
import hashlib
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation

from .db import connect

KEY = ["price_date", "market_id", "commodity_id", "unit", "pricetype", "currency"]
COLS = KEY + ["priceflag", "price", "usdprice"]


def _opt(value):
    value = (value or "").strip()
    return value or None


def _num(value, name, required=True, low=Decimal(0), high=None):
    value = _opt(value)
    if value is None:
        if required:
            raise ValueError(f"missing {name}")
        return None
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"{name} is not a number")
    if not number.is_finite() or (low is not None and number < low) or (high is not None and number > high):
        raise ValueError(f"{name} out of range")
    return number


def _text(row, name):
    value = _opt(row.get(name))
    if value is None:
        raise ValueError(f"missing {name}")
    return value


def _int(row, name):
    value = _text(row, name)
    if not value.isdigit():
        raise ValueError(f"{name} is not an integer")
    return int(value)


def _read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from enumerate(csv.DictReader(f), start=2)


def import_files(conn, markets_path, prices_path):
    with open(prices_path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    rejects = []

    with conn.transaction(), conn.cursor() as cur:
        # one import at a time
        cur.execute("SELECT pg_advisory_xact_lock(2030)")
        cur.execute("INSERT INTO import_run (price_file, sha256) VALUES (%s, %s) RETURNING run_id",
                    (str(prices_path), sha))
        run_id = cur.fetchone()["run_id"]

        for line, row in _read(markets_path):
            try:
                values = (_int(row, "market_id"), _text(row, "market"), _text(row, "countryiso3"),
                          _opt(row.get("admin1")), _opt(row.get("admin2")),
                          _num(row.get("latitude"), "latitude", False, -90, 90),
                          _num(row.get("longitude"), "longitude", False, -180, 180))
                if len(values[2]) != 3:
                    raise ValueError("countryiso3 must have 3 characters")
            except ValueError as e:
                rejects.append(("markets", line, str(e)))
                continue
            cur.execute("INSERT INTO market VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", values)

        cur.execute("SELECT market_id, market FROM market")
        markets = {r["market_id"]: r["market"] for r in cur.fetchall()}
        cur.execute("SELECT commodity_id, commodity, category FROM commodity")
        commodities = {r["commodity_id"]: (r["commodity"], r["category"]) for r in cur.fetchall()}

        cur.execute("""CREATE TEMP TABLE staging (
            line_no int, price_date date, market_id int, commodity_id int, unit text,
            pricetype text, currency text, priceflag text, price numeric, usdprice numeric
            ) ON COMMIT DROP""")
        seen, good = set(), []
        for line, row in _read(prices_path):
            try:
                try:
                    day = date.fromisoformat(_text(row, "date"))
                except ValueError:
                    raise ValueError("missing or invalid date")
                market_id, commodity_id = _int(row, "market_id"), _int(row, "commodity_id")
                if market_id not in markets:
                    raise ValueError("unknown market_id")
                if markets[market_id] != _text(row, "market"):
                    raise ValueError("market name differs from market directory")
                item = (_text(row, "commodity"), _text(row, "category"))
                record = (day, market_id, commodity_id, _text(row, "unit"), _text(row, "pricetype"),
                          _text(row, "currency"), _text(row, "priceflag"),
                          _num(row.get("price"), "price"),
                          _num(row.get("usdprice"), "usdprice", False))
                if commodities.get(commodity_id, item) != item:
                    raise ValueError("commodity_id has a different name or category")
                if record[:6] in seen:
                    raise ValueError("duplicate observation in file")
            except ValueError as e:
                rejects.append(("prices", line, str(e)))
                continue
            seen.add(record[:6])
            commodities[commodity_id] = item
            good.append((line, *record))

        for cid in {g[3] for g in good}:
            cur.execute("INSERT INTO commodity VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                        (cid, *commodities[cid]))
        with cur.copy(f"COPY staging (line_no, {', '.join(COLS)}) FROM STDIN") as copy:
            for g in good:
                copy.write_row(g)

        same_key = " AND ".join(f"p.{c} = s.{c}" for c in KEY)
        # Same key but different content: report it, keep the stored row.
        cur.execute(f"""SELECT s.line_no FROM staging s JOIN price_observation p ON {same_key}
                        WHERE (p.priceflag, p.price, p.usdprice)
                              IS DISTINCT FROM (s.priceflag, s.price, s.usdprice)""")
        conflicts = cur.fetchall()
        rejects += [("prices", r["line_no"], "conflicts with stored observation") for r in conflicts]

        cur.execute(f"""INSERT INTO price_observation ({', '.join(COLS)}, run_id)
                        SELECT {', '.join(COLS)}, %s FROM staging ORDER BY line_no
                        ON CONFLICT DO NOTHING""", (run_id,))
        loaded = cur.rowcount
        unchanged = len(good) - loaded - len(conflicts)

        cur.executemany("INSERT INTO import_rejection VALUES (%s,%s,%s,%s)",
                        [(run_id, *r) for r in rejects])
        cur.execute("UPDATE import_run SET loaded=%s, unchanged=%s, rejected=%s WHERE run_id=%s",
                    (loaded, unchanged, len(rejects), run_id))
        cur.execute("SELECT to_regprocedure('refresh_monthly()') IS NOT NULL AS ok")
        if cur.fetchone()["ok"]:
            cur.execute("SELECT refresh_monthly()")

    return dict(run_id=run_id, loaded=loaded, unchanged=unchanged, rejected=len(rejects),
                reasons=Counter(r[2] for r in rejects))


def _run(a):
    with connect(autocommit=True) as conn:
        result = import_files(conn, a.markets, a.prices)
    reasons = result.pop("reasons")
    print(result)
    for reason, n in reasons.items():
        print(f"  {n} x {reason}")


def register(sub):
    p = sub.add_parser("import", help="load the two CSV files")
    p.add_argument("--markets", default="data/wfp_markets_eth.csv")
    p.add_argument("--prices", default="data/wfp_food_prices_eth.csv")
    p.set_defaults(func=_run)
