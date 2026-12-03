#!/usr/bin/env bash
# tests/concurrency_test.sh : concurrency proof for like_post().
# Runs INSIDE the PostgreSQL container:
#   docker exec advdb-postgres bash /tmp/tests/concurrency_test.sh
# Uses seeded users 1..6 and a temporary post that is deleted at the end.
#
# Critical operation : like_post(user, post)
# Invariants         : at most one like per (user, post);
#                      posts.like_count = COUNT(*) FROM likes WHERE post_id = X
# Isolation level    : READ COMMITTED (PostgreSQL default). No SERIALIZABLE needed:
#                      the unique index and single-row relative UPDATEs are enough.
set -u
DB=${DB:-socialnet}
DBUSER=${DBUSER:-student}
PSQL="psql -U $DBUSER -d $DB -v ON_ERROR_STOP=1 -qAt"
FAILS=0

ok()  { echo "PASS: $1"; }
bad() { echo "FAIL: $1"; FAILS=$((FAILS + 1)); }
check() {   # label got wanted
    if [ "$2" = "$3" ]; then ok "$1 (got $2)"; else bad "$1 (got $2, wanted $3)"; fi
}
waited() {  # label seconds minimum
    if awk -v e="$2" -v m="$3" 'BEGIN { exit !(e >= m) }'; then
        ok "$1 (${2}s)"
    else
        bad "$1 (only ${2}s, expected >= ${3}s)"
    fi
}
cleanup() { $PSQL -c "DELETE FROM posts WHERE content = 'concurrency target';" >/dev/null 2>&1; }
trap cleanup EXIT
cleanup

BASE_LIKES=$($PSQL -c "SELECT count(*) FROM likes;")
T=$($PSQL -c "INSERT INTO posts(author_id,content,visibility) VALUES (1,'concurrency target','public') RETURNING post_id;")
echo "target post_id = $T"

echo "--- Test 1: SAME (user, post) from two overlapping sessions"
echo "    anomaly prevented: duplicate like / unique violation / counter double-increment"
$PSQL -c "BEGIN; CALL like_post(2,$T); SELECT pg_sleep(3); COMMIT;" >/dev/null &
PID_A=$!
sleep 1
S=$(date +%s.%N)
$PSQL -c "BEGIN; CALL like_post(2,$T); COMMIT;" >/dev/null
E=$(date +%s.%N)
wait "$PID_A"
DUR=$(awk -v s="$S" -v e="$E" 'BEGIN { printf "%.1f", e - s }')
waited "T1 session B waited for session A's uncommitted insert (unique index)" "$DUR" 1.0
check "T1 exactly one row in likes for (user 2, target)" \
      "$($PSQL -c "SELECT count(*) FROM likes WHERE user_id = 2 AND post_id = $T;")" 1
check "T1 like_count incremented once (ON CONFLICT DO NOTHING skipped the trigger)" \
      "$($PSQL -c "SELECT like_count FROM posts WHERE post_id = $T;")" 1

echo "--- Test 2: DIFFERENT users, same post, overlapping sessions"
echo "    anomaly prevented: lost update on posts.like_count"
$PSQL -c "BEGIN; CALL like_post(3,$T); SELECT pg_sleep(3); COMMIT;" >/dev/null &
PID_A=$!
sleep 1
S=$(date +%s.%N)
$PSQL -c "BEGIN; CALL like_post(4,$T); COMMIT;" >/dev/null
E=$(date +%s.%N)
wait "$PID_A"
DUR=$(awk -v s="$S" -v e="$E" 'BEGIN { printf "%.1f", e - s }')
waited "T2 session B waited for the posts row lock held by session A" "$DUR" 1.0
check "T2 three rows in likes (users 2,3,4)" \
      "$($PSQL -c "SELECT count(*) FROM likes WHERE post_id = $T;")" 3
check "T2 like_count = 3, no increment lost" \
      "$($PSQL -c "SELECT like_count FROM posts WHERE post_id = $T;")" 3

echo "--- Test 3: stress, 16 clients x 100 calls on the same post (pgbench)"
if command -v pgbench >/dev/null 2>&1; then
    printf '\\set u random(1,6)\nCALL like_post(:u, %s);\n' "$T" > /tmp/like_stress.sql
    OUT=$(pgbench -n -f /tmp/like_stress.sql -c 16 -j 4 -t 100 -U "$DBUSER" "$DB" 2>&1)
    FAILED=$(echo "$OUT" | sed -n 's/.*number of failed transactions: \([0-9]*\).*/\1/p')
    check "T3 failed transactions (deadlocks / errors)" "${FAILED:-0}" 0
    check "T3 one row per distinct user (users 1..6), no duplicates" \
          "$($PSQL -c "SELECT count(*) FROM likes WHERE post_id = $T;")" 6
    check "T3 like_count equals COUNT(likes) after 1600 concurrent calls" \
          "$($PSQL -c "SELECT like_count FROM posts WHERE post_id = $T;")" \
          "$($PSQL -c "SELECT count(*) FROM likes WHERE post_id = $T;")"
else
    echo "SKIP: pgbench not found in this container (Tests 1 and 2 are the required proof)"
fi

check "GLOBAL invariant: posts whose like_count differs from COUNT(likes)" \
      "$($PSQL -c "SELECT count(*) FROM posts p LEFT JOIN (SELECT post_id, count(*) c FROM likes GROUP BY post_id) l USING (post_id) WHERE p.like_count <> COALESCE(l.c,0);")" 0

cleanup
check "cleanup restored the original number of likes" \
      "$($PSQL -c "SELECT count(*) FROM likes;")" "$BASE_LIKES"

echo "concurrency tests finished: $FAILS failure(s)"
[ "$FAILS" -eq 0 ]
