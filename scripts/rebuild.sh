#!/usr/bin/env bash
# scripts/rebuild.sh : Linux/macOS/Git-Bash equivalent of rebuild.ps1.
#   bash scripts/rebuild.sh
# Assumes the lab container is already running:
#   (cd /path/to/advdb-lab && docker compose --profile sql up -d postgres)
set -euo pipefail

C=${CONTAINER:-advdb-postgres}
DB=${DB:-socialnet}
U=${DBUSER:-student}

cd "$(dirname "$0")/.."

docker exec "$C" psql -U "$U" -d postgres -v ON_ERROR_STOP=1 -q \
    -c "DROP DATABASE IF EXISTS $DB WITH (FORCE);" -c "CREATE DATABASE $DB;"

docker exec "$C" rm -rf /tmp/postgres /tmp/tests
docker cp postgres "$C:/tmp/postgres"
docker cp tests    "$C:/tmp/tests"

for f in postgres/0{1..7}_*.sql postgres/seeds/01_reference_data.sql; do
    echo "-> $f"
    docker exec "$C" psql -U "$U" -d "$DB" -v ON_ERROR_STOP=1 -q -f "/tmp/$f"
done

for t in step1 step2 step3 step4 step5 step6 step7; do
    echo "== tests/${t}_check.sql"
    docker exec "$C" psql -U "$U" -d "$DB" -f "/tmp/tests/${t}_check.sql" 2>&1 | grep -E "PASS|FAIL|ERROR" || true
done
echo "== tests/verify.sql"
docker exec "$C" psql -U "$U" -d "$DB" -f /tmp/tests/verify.sql 2>&1 | grep -E "PASS|FAIL|ERROR|SKIP|INFO" || true
echo "== concurrency proof"
docker exec "$C" bash /tmp/tests/concurrency_test.sh
echo "Rebuild complete: database '$DB' is ready."
