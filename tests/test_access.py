"""Member 1: role permissions."""
import psycopg
import pytest


@pytest.mark.parametrize("role, sql", [
    ("analyst", "INSERT INTO review_case (observation_id, reason) VALUES (1, 'x')"),
    ("analyst", "UPDATE review_case SET priority = 'high'"),
    ("reviewer", "UPDATE price_observation SET price = 1"),
    ("reviewer", "DELETE FROM price_observation"),
    ("reviewer", "UPDATE case_audit SET reviewer = 'x'"),
    ("reviewer", "DELETE FROM case_audit"),
])
def test_denied(db, role, sql):
    db.execute(f"SET ROLE {role}")
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        db.execute(sql)


def test_reviewer_can_file_and_resolve(db):
    from monitor.review import file_case, resolve
    db.execute("SET ROLE reviewer")
    case_id, _ = file_case(db, 1, "check", is_test=True)
    resolve(db, case_id, "Keep", "fine")
