-- postgres/06_views.sql
-- 1) public_post_feed        : ordinary view (always live)
-- 2) user_engagement_summary : materialized view (precomputed, refreshed on demand)
-- Depends on 02_schema.sql.

-- 1. Ordinary view -----------------------------------------------------------
-- security_invoker = true (PostgreSQL 15+): the view runs with the CALLER's
-- privileges, so table GRANTs and Row-Level Security on posts/users still
-- apply to whoever queries the view. Without it, the view would run as its
-- owner and silently bypass RLS.
-- Only public posts of active authors are exposed. email and password_hash
-- are deliberately not selected. Order at query time:
--   SELECT * FROM public_post_feed ORDER BY created_at DESC LIMIT 20;
CREATE VIEW public_post_feed
WITH (security_invoker = true) AS
SELECT p.post_id,
       p.author_id,
       u.username AS author_username,
       p.content,
       p.created_at,
       p.like_count
FROM posts p
JOIN users u ON u.user_id = p.author_id
WHERE p.visibility = 'public'
  AND u.status = 'active';

COMMENT ON VIEW public_post_feed IS
    'Live feed of public posts by active authors; security_invoker so RLS and grants apply to the caller.';

-- 2. Materialized view -------------------------------------------------------
-- One row per user (users with no activity show zeros).
--   post_count     : posts written by the user
--   likes_received : likes on the user's posts
--   comment_count  : comments on the user's posts (received, not written)
-- Each measure is aggregated in its own subquery BEFORE joining. Joining
-- posts x likes x comments directly would multiply rows (a post with 2 likes
-- and 3 comments would count 6). likes has a composite PK (user_id, post_id)
-- and no like_id, so COUNT(DISTINCT like_id) would not even exist; separate
-- aggregation makes DISTINCT unnecessary.
CREATE MATERIALIZED VIEW user_engagement_summary AS
WITH pc AS (
    SELECT author_id, COUNT(*) AS post_count
    FROM posts
    GROUP BY author_id
),
lc AS (
    SELECT p.author_id, COUNT(*) AS likes_received
    FROM likes l
    JOIN posts p ON p.post_id = l.post_id
    GROUP BY p.author_id
),
cc AS (
    SELECT p.author_id, COUNT(*) AS comment_count
    FROM comments c
    JOIN posts p ON p.post_id = c.post_id
    GROUP BY p.author_id
)
SELECT u.user_id,
       u.username,
       COALESCE(pc.post_count, 0)     AS post_count,
       COALESCE(lc.likes_received, 0) AS likes_received,
       COALESCE(cc.comment_count, 0)  AS comment_count
FROM users u
LEFT JOIN pc ON pc.author_id = u.user_id
LEFT JOIN lc ON lc.author_id = u.user_id
LEFT JOIN cc ON cc.author_id = u.user_id
WITH DATA;

-- A UNIQUE index is required for REFRESH MATERIALIZED VIEW CONCURRENTLY, which
-- refreshes without blocking readers. (It is on the view, not a Component C
-- tuning index on the base tables.)
CREATE UNIQUE INDEX uq_user_engagement_summary_user
    ON user_engagement_summary (user_id);

COMMENT ON MATERIALIZED VIEW user_engagement_summary IS
    'Per-user post_count, likes_received, comment_count. Stale until REFRESH MATERIALIZED VIEW [CONCURRENTLY].';