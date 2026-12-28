"""Member 5: duplicates, queue order, concurrency, rollback, outside-app audit."""
import threading
import time

import psycopg
import pytest

from conftest import open_db
from monitor.review import file_case, queue, resolve


def audits(db):
    return db.execute("SELECT count(*) AS n FROM case_audit").fetchone()["n"]


def test_second_filing_returns_same_case(db):
    first = file_case(db, 1, "a", is_test=True)
    assert file_case(db, 1, "b", is_test=True) == (first[0], False)


def test_queue_order(db):
    a, _ = file_case(db, 1, "old normal", is_test=True)
    b, _ = file_case(db, 2, "old high", "high", True)
    c, _ = file_case(db, 3, "new high", "high", True)
    assert [r["case_id"] for r in queue(db)] == [b, c, a]


def test_concurrent_resolution(db):
    case_id, _ = file_case(db, 1, "a", is_test=True)
    errors = []
    with open_db() as first, open_db(autocommit=True) as second:
        # first resolver updates but has not committed yet
        first.execute("""UPDATE review_case SET status='resolved', decision='Keep',
                         decision_reason='first' WHERE case_id=%s""", (case_id,))

        def late():
            try:
                resolve(second, case_id, "Follow up", "second")
            except ValueError as e:
                errors.append(e)

        t = threading.Thread(target=late)
        t.start()
        time.sleep(1)
        assert t.is_alive(), "second resolver should be waiting on the row lock"
        first.commit()
        t.join(10)
    assert len(errors) == 1
    assert audits(db) == 1


def test_failure_rolls_back(db):
    case_id, _ = file_case(db, 1, "a", is_test=True)
    with pytest.raises(psycopg.errors.DivisionByZero):
        with db.transaction():
            resolve(db, case_id, "Keep", "r")
            db.execute("SELECT 1/0")
    assert audits(db) == 0
    assert [r["case_id"] for r in queue(db)] == [case_id]


def test_direct_sql_is_audited_and_final(db):
    case_id, _ = file_case(db, 1, "a", is_test=True)
    db.execute("""UPDATE review_case SET status='resolved', decision='Keep',
                  decision_reason='psql' WHERE case_id=%s""", (case_id,))
    assert audits(db) == 1
    with pytest.raises(psycopg.errors.RaiseException):
        db.execute("UPDATE review_case SET priority='high' WHERE case_id=%s", (case_id,))
