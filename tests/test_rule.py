"""Member 4: group rule edge cases."""
from datetime import date

import pytest

from conftest import HEADER, price_row
from monitor.importer import import_files
from monitor.rule import rule

P = dict(commodity=1, unit="100 KG", pricetype="Retail", currency="ETB", flags=["actual"],
         start=date(2025, 1, 1), end=date(2025, 12, 1), first=1, second=2)


@pytest.mark.parametrize("prices, expected", [
    ({1: (120, 100), 2: (120, 100)}, [2]),        # exactly 20% counts
    ({1: (119, 100), 2: (130, 100)}, []),         # just under 20%
    ({1: (130, 100), 2: (100, 130)}, []),         # dearer market switches
    ({1: (130, 100), 3: (130, 100)}, []),         # February missing
    ({1: (130, 100), 2: (130, None)}, []),        # one price missing
    ({1: (0, 100), 2: (130, 100)}, []),           # zero price
    ({1: (100, 130), 2: (100, 130), 3: (100, 130)}, [2, 3]),
])
def test_rule(db, files, prices, expected):
    markets, path = files
    db.execute("TRUNCATE price_observation CASCADE")
    rows = [price_row(m, market, v) for m, pair in prices.items()
            for market, v in zip((1, 2), pair) if v is not None]
    path.write_text(HEADER + "".join(rows))
    import_files(db, markets, path)
    assert [r["later_month"].month for r in rule(db, P)] == expected
