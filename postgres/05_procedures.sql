-- postgres/05_procedures.sql
-- User-facing write operation: like a post. Idempotent and validated.
-- Depends on 02_schema.sql (tables), 03_functions.sql (can_view_post) and
-- 04_triggers.sql (the trigger that maintains posts.like_count).
--
-- Error codes (so callers and tests can tell failures apart):
--   22004 null_value_not_allowed : a NULL argument
--   P0002 no_data_found          : unknown user or unknown post
--   42501 insufficient_privilege : user not active, or cannot view the post
--
-- The procedure never COMMITs or ROLLBACKs itself: the caller owns the
-- transaction, so the INSERT and the trigger's counter UPDATE stay atomic.

CREATE OR REPLACE PROCEDURE like_post(p_user_id BIGINT, p_post_id BIGINT)
LANGUAGE plpgsql
AS $$
DECLARE
    v_status VARCHAR(15);
BEGIN
    IF p_user_id IS NULL OR p_post_id IS NULL THEN
        RAISE EXCEPTION 'like_post: user_id and post_id are required'
            USING ERRCODE = '22004';
    END IF;

    SELECT status INTO v_status FROM users WHERE user_id = p_user_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Unknown user %', p_user_id
            USING ERRCODE = 'P0002';
    END IF;
    IF v_status <> 'active' THEN
        RAISE EXCEPTION 'User % is % and cannot like posts', p_user_id, v_status
            USING ERRCODE = '42501';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM posts WHERE post_id = p_post_id) THEN
        RAISE EXCEPTION 'Unknown post %', p_post_id
            USING ERRCODE = 'P0002';
    END IF;
    IF NOT can_view_post(p_user_id, p_post_id) THEN
        RAISE EXCEPTION 'User % cannot view post % and so cannot like it', p_user_id, p_post_id
            USING ERRCODE = '42501';
    END IF;

    -- Idempotent write: a repeated like is silently absorbed. When no row is
    -- inserted, the AFTER INSERT trigger does not fire, so like_count is untouched.
    INSERT INTO likes(user_id, post_id)
    VALUES (p_user_id, p_post_id)
    ON CONFLICT (user_id, post_id) DO NOTHING;
END;
$$;

COMMENT ON PROCEDURE like_post(BIGINT, BIGINT) IS
    'Idempotent like: validates user (active) and post (exists, visible), then INSERT ... ON CONFLICT DO NOTHING.';