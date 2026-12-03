-- postgres/04_triggers.sql
-- Attaches update_post_like_count() (defined in 03_functions.sql) to likes.
-- AFTER ... FOR EACH ROW: the likes row is already written (and has passed
-- the PK and FK checks) when the counter is updated, and the counter change
-- belongs to the same transaction as the INSERT/DELETE that caused it.
-- CREATE OR REPLACE TRIGGER (PostgreSQL 14+) makes this script re-runnable.

CREATE OR REPLACE TRIGGER trg_likes_count_insert
AFTER INSERT ON likes
FOR EACH ROW
EXECUTE FUNCTION update_post_like_count();

CREATE OR REPLACE TRIGGER trg_likes_count_delete
AFTER DELETE ON likes
FOR EACH ROW
EXECUTE FUNCTION update_post_like_count();