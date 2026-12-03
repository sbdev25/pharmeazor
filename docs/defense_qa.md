# Component A: oral defense notes

## 1. Live demo script (about 6 minutes)
1. `scripts\rebuild.ps1`: show the ordered scripts running without error, then `ALL TESTS PASSED`.
2. `\dt`, `\d profiles`, `\d likes`: PK/FK/CHECK/UNIQUE, composite `location`, array `interests`, the two triggers.
3. Constraint rejection: self-follow, duplicate username, bad visibility (all in `step2_check.sql` output).
4. `SELECT can_view_post(...)` for the 6 cases; `SELECT * FROM get_post_engagement(1);` against raw `COUNT(*)`.
5. `CALL like_post(5,4);` twice; show `like_count` moves once. `DELETE FROM likes ...`; counter goes down once.
6. Materialized view: show stale value, `REFRESH MATERIALIZED VIEW`, show updated value.
7. `SET ROLE social_write; SET app.user_id='2';` show visible posts, then another user, then `SET ROLE social_read`.
8. `docker exec advdb-postgres bash /tmp/tests/concurrency_test.sh`: two sessions, one row, counter +1.

## 2. Requirement -> evidence
| Requirement | Where | Proof |
| :-- | :-- | :-- |
| >= 6 normalized tables, PK/FK/CHECK/UNIQUE | `02_schema.sql` (8 tables) | `verify.sql` A1-A5, `step2_check.sql` |
| Composite type + array | `01_types.sql`, `profiles.interests` | `step1_check.sql`, `verify.sql` C16-C17 |
| Inheritance or written justification | section 4 below | report |
| >= 2 functions, trigger, procedure | `03`, `04`, `05` | `step3`, `step4`, `step5` checks |
| Concurrency, anomaly + mechanism named | section 3 below | `concurrency_test.sh` |
| Ordinary + materialized view | `06_views.sql` | `step6_check.sql`, `verify.sql` C18-C22 |
| >= 3 roles, GRANT/REVOKE, RLS | `07_security.sql` | `step7_check.sql` (43 checks) |
| Reproducible rebuild | `scripts/rebuild.ps1`, README | clean run |

## 3. Concurrency analysis (critical operation: `like_post`)
Invariants: a user likes a post at most once; `posts.like_count = COUNT(*)` of its likes.
Isolation level: READ COMMITTED (default). It is enough because every conflict is resolved
by a unique index or a single-row relative UPDATE; there is no read-then-decide logic.

| Anomaly | Mechanism | Evidence |
| :-- | :-- | :-- |
| Duplicate like (two sessions, same user and post) | PK `(user_id, post_id)`; `ON CONFLICT DO NOTHING` waits for the other transaction, then skips | Test 1: waited, 1 row |
| Counter double increment | skipped insert fires no AFTER INSERT trigger | Test 1: `like_count` = 1 |
| Lost update on `like_count` | `SET like_count = like_count + 1` takes the row lock; the second update waits, then re-reads the committed value | Test 2: count = 3 |
| Partial failure | INSERT and trigger UPDATE are one transaction | step 4/5 checks |
| Hot-row contention | single-row lock serializes writers, no deadlock (consistent lock order) | Test 3: 0 failures, 1600 calls |

## 4. Why no table inheritance
All posts live in one `posts` table with a `visibility` discriminator. Inherited child tables do
not share unique indexes and cannot be the target of one foreign key, but `comments`, `likes` and
`post_hashtags` all reference `posts(post_id)`. Visibility is a value, not a different shape of data,
so a column is the simpler and safer model.

## 5. Likely questions and short answers
1. **Why PostgreSQL and Neo4j together?** Relational integrity and transactions for the system of record; multi-hop traversals (recommendations, shortest path) are natural in a graph. Postgres stays the source of truth.
2. **Why is it 3NF?** Every non-key column depends on the key only. Credentials and profile are split, repeating groups became tables. The one deliberate denormalization is `like_count`, kept exact by a trigger and verifiable with `get_post_engagement`.
3. **Why a trigger for `like_count`?** The invariant then holds for every writer (procedure, psql, import). Application code protects only the application.
4. **Cost of that trigger?** Writes to one popular post serialize on its row lock. That is the price of a synchronous exact counter; the alternative is stale batch counts.
5. **Why `ON CONFLICT DO NOTHING` and not catching the exception?** It is atomic, needs no subtransaction, and a skipped insert fires no trigger.
6. **Why `GENERATED ALWAYS AS IDENTITY`, not `SERIAL`?** SQL standard, owned by the column, and manual IDs are refused unless `OVERRIDING SYSTEM VALUE` (used only in the seed).
7. **Why a CHECK calling a function for coordinates?** Composite fields have no constraints of their own. A CHECK is declarative and cannot be disabled like a trigger. The function returns TRUE/FALSE, never NULL, because CHECK treats NULL as pass.
8. **Array or junction table?** `interests` are simple labels read with `@>` (GIN-friendly), so an array fits. Hashtags are shared across posts, queried both ways and need a vocabulary: junction table.
9. **Why `security_invoker` on the view?** Without it the view runs as its owner and bypasses RLS and the caller's grants.
10. **Why RLS enabled but not forced?** The owner must stay unfiltered for bulk loads, benchmarks and the SECURITY DEFINER trigger. With FORCE it would be filtered too.
11. **Why is the trigger function SECURITY DEFINER?** A user liking someone else's post cannot update that post under RLS; the counter would silently not move. It runs as owner with a pinned `search_path`.
12. **Why can `social_write` not UPDATE `like_count`?** Column-level `UPDATE (content, visibility)`, so the counter can only change through the trigger.
13. **View vs materialized view?** View: always current, recomputed each time. Materialized: fast, stale until REFRESH; `CONCURRENTLY` needs a unique index and does not block readers.
14. **What does RLS not protect?** Foreign key checks bypass RLS, and `comments`/`likes` have no policies; adding them is the natural next hardening step.
15. **Why soft delete?** History and counters stay consistent; FKs to `users` are `RESTRICT`, `social_write` has no DELETE on `users`.
16. **How do you detect counter drift?** `verify.sql` B1 and the concurrency script compare `like_count` with `COUNT(likes)` for every post.
17. **Why drop the database instead of `down -v`?** The lab volume is shared with other chapters; dropping only `socialnet` gives the same clean state without destroying their data.
18. **What would you change at scale?** Index plan from Component C (BTREE on `posts(author_id, created_at)`, GIN on `interests`), partition `posts` by `created_at`, asynchronous counters for viral posts.
19. **Known limits?** `like_post` trusts its `p_user_id` (the application authenticates and sets `app.user_id`); TRUNCATE bypasses triggers (revoked from admin); the materialized view is refreshed by the owner only.
