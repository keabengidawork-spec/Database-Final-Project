# Ethiopian Market Price Monitor

Data: World Food Programme (WFP) Price Database via HDX, CC BY 3.0 IGO.
https://data.humdata.org/dataset/wfp-food-prices-for-ethiopia
License: https://creativecommons.org/licenses/by/3.0/igo/legalcode

## Run from an empty database (PostgreSQL 16, Python 3.10+, bash)
1. `pip install -r requirements.txt`
2. Put the two course CSV files in `data/`.
3. `cp .env.example .env`, set passwords, then `set -a; source .env; set +a`
4. As a PostgreSQL superuser: `./scripts/setup.sh`
5. Import: `PGUSER=importer_user PGPASSWORD=$IMPORTER_PASSWORD python -m monitor.cli import`
6. Analyst: `PGUSER=analyst_user PGPASSWORD=$ANALYST_PASSWORD python -m monitor.cli coverage --commodity ID --unit "100 KG"`
7. Reviewer: same pattern with `reviewer_user`, for `file`, `queue`, `resolve`.

Commands: import, history, compare, changes, coverage, rule, file, queue, resolve, cases, trace.
Add `--help` to any command.

## Checks (as superuser)
- `pytest`
- `python -m scripts.explain`
- `./scripts/backup_restore.sh`

## Contributions
| Member | Name | Contribution | Test |
|---|---|---|---|
| 1 | Keab Engidawork | setup, CLI, roles, restore | tests/test_access.py |
| 2 | Guta Teshome | schema, import | tests/test_import.py |
| 3 | Elohe Fikadu | history, comparison, materialized view, plan | tests/test_history.py |
| 4 | Mahilet Degarage | changes, coverage, group rule | tests/test_changes.py, tests/test_rule.py |
| 5 | Mikiyas Kidane | review workflow, audit, concurrency | tests/test_review.py |
