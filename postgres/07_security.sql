-- postgres/07_security.sql
-- Roles, privileges (GRANT / REVOKE) and Row-Level Security (RLS).
-- Depends on 02..06. Safe to re-run (roles and policies are replaced, not duplicated).
--
-- RLS context: the application tells the database who is acting with
--     SET app.user_id = '<user_id>';        -- or SET LOCAL inside a transaction
-- The table owner and superusers bypass RLS. RLS is ENABLED but deliberately
-- NOT FORCED: the owner role must stay unfiltered for bulk loading, benchmarks
-- and for SECURITY DEFINER code (see section 3).

-- 1. ROLES -------------------------------------------------------------------
-- Roles are cluster-wide, so create them only if missing.
DO $$
DECLARE
    r TEXT;
BEGIN
    FOREACH r IN ARRAY ARRAY['social_read', 'social_write', 'social_admin'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format(
                'CREATE ROLE %I NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS', r);
        END IF;
    END LOOP;
END $$;

-- 2. BASELINE LOCKDOWN (REVOKE from PUBLIC) -----------------------------------
REVOKE ALL ON ALL TABLES    IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- Business routines are executable only by the roles granted below.
-- is_valid_geo_location() is intentionally left PUBLIC: it is a pure validator
-- used by the profiles CHECK constraint, which runs as the inserting role.
REVOKE EXECUTE ON FUNCTION  can_view_post(BIGINT, BIGINT)  FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION  get_post_engagement(BIGINT)    FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION  update_post_like_count()       FROM PUBLIC;
REVOKE EXECUTE ON PROCEDURE like_post(BIGINT, BIGINT)      FROM PUBLIC;

GRANT USAGE ON SCHEMA public TO social_read, social_write, social_admin;

-- 3. TRIGGER FUNCTION RUNS AS ITS OWNER ----------------------------------------
-- The like_count UPDATE must work no matter who liked the post and must not be
-- filtered by RLS or blocked by missing column privileges. search_path is pinned
-- so a caller cannot hijack object names inside a SECURITY DEFINER function.
ALTER FUNCTION update_post_like_count()
    SECURITY DEFINER
    SET search_path = public, pg_temp;

-- 4. social_read: read-only consumer -------------------------------------------
-- No access to comments, likes, follows or post_hashtags (they have no RLS and
-- would reveal activity on private posts). Users: non-sensitive columns only.
GRANT SELECT ON posts, hashtags, public_post_feed, user_engagement_summary TO social_read;
GRANT SELECT (user_id, username, status, created_at) ON users TO social_read;

-- 5. social_write: standard application role ----------------------------------
-- Read everything the application needs; write only what the domain allows.
GRANT SELECT ON users, profiles, posts, comments, likes, follows, hashtags,
                post_hashtags, public_post_feed, user_engagement_summary
    TO social_write;

GRANT INSERT, UPDATE         ON users         TO social_write;  -- no DELETE: soft-delete only
GRANT INSERT, UPDATE, DELETE ON profiles      TO social_write;
GRANT INSERT, DELETE         ON posts         TO social_write;
GRANT UPDATE (content, visibility) ON posts   TO social_write;  -- like_count / author_id untouchable
GRANT INSERT, DELETE         ON comments      TO social_write;
GRANT UPDATE (content)       ON comments      TO social_write;
GRANT INSERT, DELETE         ON likes         TO social_write;  -- no UPDATE: counter stays consistent
GRANT INSERT, DELETE         ON follows       TO social_write;
GRANT INSERT                 ON hashtags      TO social_write;
GRANT INSERT, DELETE         ON post_hashtags TO social_write;

GRANT EXECUTE ON FUNCTION  can_view_post(BIGINT, BIGINT) TO social_write;
GRANT EXECUTE ON FUNCTION  get_post_engagement(BIGINT)   TO social_write;
GRANT EXECUTE ON PROCEDURE like_post(BIGINT, BIGINT)     TO social_write;

-- 6. social_admin: data and policy administration, NOT a superuser -------------
-- Full DML on the tables, but no DDL (it does not own the objects) and no
-- BYPASSRLS: it sees every post through an explicit policy (section 7).
GRANT ALL ON users, profiles, posts, comments, likes, follows, hashtags, post_hashtags
    TO social_admin;
GRANT SELECT ON public_post_feed, user_engagement_summary TO social_admin;
GRANT EXECUTE ON FUNCTION  can_view_post(BIGINT, BIGINT) TO social_admin;
GRANT EXECUTE ON FUNCTION  get_post_engagement(BIGINT)   TO social_admin;
GRANT EXECUTE ON PROCEDURE like_post(BIGINT, BIGINT)     TO social_admin;

-- Targeted REVOKE: TRUNCATE does not fire row triggers, so TRUNCATE likes would
-- leave every posts.like_count stale. Only the owner may do it (then recompute).
REVOKE TRUNCATE ON likes FROM social_admin;

-- 7. ROW-LEVEL SECURITY ON posts -----------------------------------------------
ALTER TABLE posts ENABLE ROW LEVEL SECURITY;   -- NOT FORCED (see header)

DROP POLICY IF EXISTS posts_owner_select     ON posts;
DROP POLICY IF EXISTS posts_followers_select ON posts;
DROP POLICY IF EXISTS posts_owner_insert     ON posts;
DROP POLICY IF EXISTS posts_owner_update     ON posts;
DROP POLICY IF EXISTS posts_owner_delete     ON posts;
DROP POLICY IF EXISTS posts_admin_all        ON posts;

-- Permissive policies are OR-ed. SELECT: public posts, or your own.
CREATE POLICY posts_owner_select ON posts
    FOR SELECT TO social_read, social_write
    USING (
        visibility = 'public'
        OR author_id = NULLIF(current_setting('app.user_id', true), '')::BIGINT
    );

-- SELECT: followers-only posts of authors the acting user follows.
-- (Same rule as can_view_post(), so like_post() behaves consistently under RLS.)
CREATE POLICY posts_followers_select ON posts
    FOR SELECT TO social_write
    USING (
        visibility = 'followers'
        AND EXISTS (
            SELECT 1
              FROM follows f
             WHERE f.follower_id = NULLIF(current_setting('app.user_id', true), '')::BIGINT
               AND f.followed_id = posts.author_id
        )
    );

-- Writes: only as yourself. With no app.user_id the comparison is NULL, so
-- the check fails and nothing is written (fail closed).
CREATE POLICY posts_owner_insert ON posts
    FOR INSERT TO social_write
    WITH CHECK (author_id = NULLIF(current_setting('app.user_id', true), '')::BIGINT);

CREATE POLICY posts_owner_update ON posts
    FOR UPDATE TO social_write
    USING      (author_id = NULLIF(current_setting('app.user_id', true), '')::BIGINT)
    WITH CHECK (author_id = NULLIF(current_setting('app.user_id', true), '')::BIGINT);

CREATE POLICY posts_owner_delete ON posts
    FOR DELETE TO social_write
    USING (author_id = NULLIF(current_setting('app.user_id', true), '')::BIGINT);

-- Admin: explicit full access (a role attribute BYPASSRLS is avoided on purpose).
CREATE POLICY posts_admin_all ON posts
    FOR ALL TO social_admin
    USING (true) WITH CHECK (true);