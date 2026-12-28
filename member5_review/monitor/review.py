"""Member 5: file, list and resolve review cases.

Isolation: READ COMMITTED. The UPDATE locks the case row; a second resolver waits,
re-checks status = 'open' after the first commits, and updates nothing.
"""
from .db import connect
from .output import show

DECISIONS = ["Keep", "Follow up", "Insufficient evidence"]


def file_case(conn, observation_id, reason, priority="normal", is_test=False):
    """Return (case_id, created). A second filing returns the open case."""
    with conn.transaction():
        for _ in range(3):
            row = conn.execute(
                """INSERT INTO review_case (observation_id, reason, priority, is_test)
                   VALUES (%s, %s, %s, %s)
                   ON CONFLICT (observation_id) WHERE status = 'open' DO NOTHING
                   RETURNING case_id""",
                (observation_id, reason, priority, is_test)).fetchone()
            if row:
                return row["case_id"], True
            row = conn.execute(
                "SELECT case_id FROM review_case WHERE observation_id = %s AND status = 'open'",
                (observation_id,)).fetchone()
            if row:
                return row["case_id"], False
    raise RuntimeError("case changed while filing; try again")


def resolve(conn, case_id, decision, reason):
    with conn.transaction():
        cur = conn.execute(
            """UPDATE review_case SET status = 'resolved', decision = %s, decision_reason = %s
               WHERE case_id = %s AND status = 'open'""", (decision, reason, case_id))
        if cur.rowcount != 1:
            raise ValueError(f"case {case_id} does not exist or is already resolved")


def queue(conn):
    return conn.execute(
        """SELECT case_id, observation_id, market, commodity, price_date, price,
                  priority, opened_at, reason, is_test
           FROM v_case_status WHERE status = 'open'
           ORDER BY (priority = 'high') DESC, opened_at, case_id""").fetchall()


def _file(a):
    with connect(autocommit=True) as conn:
        case_id, created = file_case(conn, a.observation, a.reason, a.priority, a.test)
    print(f"Opened case {case_id}" if created else f"Already open as case {case_id}")


def _resolve(a):
    with connect(autocommit=True) as conn:
        try:
            resolve(conn, a.case, a.decision, a.reason)
        except ValueError as e:
            raise SystemExit(str(e))
    print(f"Case {a.case} resolved: {a.decision}")


def _queue(a):
    with connect() as conn:
        show(queue(conn))


def _cases(a):
    with connect() as conn:
        show(conn.execute("SELECT * FROM v_case_status ORDER BY case_id").fetchall())


def _trace(a):
    with connect() as conn:
        show(conn.execute(
            """SELECT p.*, k.market, m.commodity FROM price_observation p
               JOIN market k USING (market_id) JOIN commodity m USING (commodity_id)
               WHERE p.observation_id = ANY (%s) ORDER BY p.observation_id""",
            (a.ids,)).fetchall())


def register(sub):
    p = sub.add_parser("file", help="open a review case")
    p.add_argument("observation", type=int)
    p.add_argument("--reason", required=True)
    p.add_argument("--priority", choices=["normal", "high"], default="normal")
    p.add_argument("--test", action="store_true", help="mark as a test record")
    p.set_defaults(func=_file)
    p = sub.add_parser("resolve", help="decide an open case")
    p.add_argument("case", type=int)
    p.add_argument("--decision", choices=DECISIONS, required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=_resolve)
    sub.add_parser("queue", help="open cases").set_defaults(func=_queue)
    sub.add_parser("cases", help="all cases with status and decision").set_defaults(func=_cases)
    p = sub.add_parser("trace", help="show source observations by ID")
    p.add_argument("ids", type=int, nargs="+")
    p.set_defaults(func=_trace)
