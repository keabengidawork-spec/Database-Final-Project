#!/usr/bin/env bash
# Member 1: create the database, schema and login users. Run as a PostgreSQL superuser.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${PGDATABASE:?}" "${ANALYST_PASSWORD:?}" "${REVIEWER_PASSWORD:?}" "${IMPORTER_PASSWORD:?}"

exists=$(psql -d postgres -v db="$PGDATABASE" -tA <<'SQL'
SELECT 1 FROM pg_database WHERE datname = :'db';
SQL
)
[ "$exists" = 1 ] || createdb "$PGDATABASE"

for f in sql/*.sql; do psql -q -v ON_ERROR_STOP=1 -f "$f"; done

make_user() {  # name role password
  psql -q -v ON_ERROR_STOP=1 -v u="$1" -v r="$2" -v p="$3" <<'SQL'
SELECT format('CREATE ROLE %I LOGIN', :'u')
 WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'u') \gexec
ALTER ROLE :"u" PASSWORD :'p';
GRANT :"r" TO :"u";
SQL
}
make_user analyst_user  analyst  "$ANALYST_PASSWORD"
make_user reviewer_user reviewer "$REVIEWER_PASSWORD"
make_user importer_user importer "$IMPORTER_PASSWORD"
echo "Database $PGDATABASE is ready."
