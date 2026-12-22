#!/usr/bin/env bash
# Member 1: dump, restore into a second database, compare. Run as superuser.
set -euo pipefail
: "${PGDATABASE:?}"
SRC=$PGDATABASE
DST=${SRC}_restore
DUMP=${1:-backup.dump}

pg_dump -Fc -f "$DUMP" "$SRC"
dropdb --if-exists "$DST"
createdb "$DST"
pg_restore --exit-on-error -d "$DST" "$DUMP"

check() {
  psql -d "$1" -v ON_ERROR_STOP=1 -tA <<'SQL'
SELECT 'market', count(*) FROM market;
SELECT 'commodity', count(*) FROM commodity;
SELECT 'price_observation', count(*) FROM price_observation;
SELECT 'monthly_price', count(*) FROM monthly_price;
SELECT 'review_case', count(*) FROM review_case;
SELECT 'case_audit', count(*) FROM case_audit;
SELECT * FROM v_case_status ORDER BY case_id;
SQL
}
a=$(check "$SRC"); b=$(check "$DST")
echo "$a"
[ "$a" = "$b" ] && echo "RESTORE VERIFIED" || { echo "MISMATCH"; diff <(echo "$a") <(echo "$b"); exit 1; }
