"""Member 2: invalid rows, duplicates, repeat import."""
from conftest import HEADER, ROWS, price_row
from monitor.importer import import_files


def snapshot(db):
    return [db.execute(f"SELECT * FROM {t} ORDER BY 1").fetchall()
            for t in ("price_observation", "review_case", "case_audit")]


def test_second_import_preserves_data_and_history(db, files):
    from monitor.review import file_case, resolve
    case_id, _ = file_case(db, 1, "check", is_test=True)
    resolve(db, case_id, "Keep", "fine")
    before = snapshot(db)
    result = import_files(db, *files)
    assert (result["loaded"], result["unchanged"], result["rejected"]) == (0, 5, 0)
    assert snapshot(db) == before


def test_bad_rows_rejected(db, files):
    markets, prices = files
    prices.write_text(HEADER + "".join(ROWS) + ROWS[0]           # duplicate
                      + price_row(5, 1, "abc")                   # not a number
                      + price_row(6, 1, -1)                      # negative
                      + price_row(1, 1, 999).replace("Alpha,1", "Alpha,77"))
    result = import_files(db, markets, prices)
    assert result["rejected"] == 4
    assert result["loaded"] == 0


def test_changed_price_does_not_overwrite(db, files):
    markets, prices = files
    prices.write_text(HEADER + price_row(1, 1, 555))
    assert import_files(db, markets, prices)["reasons"]["conflicts with stored observation"] == 1
    assert db.execute("SELECT count(*) AS n FROM price_observation WHERE price = 555").fetchone()["n"] == 0


def test_missing_optional_is_null(db):
    row = db.execute("SELECT latitude FROM market WHERE market_id = 2").fetchone()
    assert row["latitude"] is None
