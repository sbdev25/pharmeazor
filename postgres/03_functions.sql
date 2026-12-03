-- postgres/03_functions.sql
-- Business logic. Depends on 02_schema.sql.
-- The trigger FUNCTION is defined here; the triggers that call it are
-- attached to likes in 04_triggers.sql.

-- A. can_view_post: central post-visibility rule (public / followers / private)
--    Rules:
--      * nonexistent post                      -> FALSE
--      * author always sees own post           -> TRUE
--      * public                                -> TRUE (even for a NULL viewer)
--      * followers: viewer must FOLLOW the author, i.e. a row
--        follows(follower_id = viewer, followed_id = author). The reverse
--        direction (author follows viewer) grants nothing.
--      * private (and anything else)           -> FALSE
--    Always returns TRUE or FALSE, never NULL.
CREATE OR REPLACE FUNCTION can_view_post(p_viewer_id BIGINT, p_post_id BIGINT)
RETURNS BOOLEAN
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_author_id  BIGINT;
    v_visibility TEXT;
BEGIN
    SELECT author_id, visibility
      INTO v_author_id, v_visibility
      FROM posts
     WHERE post_id = p_post_id;

    IF NOT FOUND THEN
        RETURN FALSE;
    END IF;

    IF v_visibility = 'public' THEN
        RETURN TRUE;
    END IF;

    -- From here on the post is not public: an anonymous viewer sees nothing.
    IF p_viewer_id IS NULL THEN
        RETURN FALSE;
    END IF;

    IF p_viewer_id = v_author_id THEN
        RETURN TRUE;
    END IF;

    IF v_visibility = 'followers' THEN
        RETURN EXISTS (
            SELECT 1
              FROM follows
             WHERE follower_id = p_viewer_id
               AND followed_id = v_author_id
        );
    END IF;

    RETURN FALSE;   -- 'private' for anyone but the author
END;
$$;

COMMENT ON FUNCTION can_view_post(BIGINT, BIGINT) IS
    'TRUE if viewer may see the post (public; author; follower on followers-only). Never NULL.';

-- B. get_post_engagement: live counts from the base tables.
--    Used to verify the denormalized posts.like_count. A nonexistent post
--    returns (0, 0), not an error.
CREATE OR REPLACE FUNCTION get_post_engagement(p_post_id BIGINT)
RETURNS TABLE(likes BIGINT, comments BIGINT)
LANGUAGE sql
STABLE
AS $$
    SELECT
        (SELECT COUNT(*) FROM likes    WHERE post_id = p_post_id),
        (SELECT COUNT(*) FROM comments WHERE post_id = p_post_id);
$$;

COMMENT ON FUNCTION get_post_engagement(BIGINT) IS
    'Live likes/comments counts for a post, computed from likes and comments.';

-- C. update_post_like_count: trigger function keeping posts.like_count in sync.
--    Atomic relative UPDATE (like_count + 1), never read-modify-write.
--    GREATEST(..., 0) is a safety net; CHECK (like_count >= 0) is the real guard.
CREATE OR REPLACE FUNCTION update_post_like_count()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE posts
           SET like_count = like_count + 1
         WHERE post_id = NEW.post_id;
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE posts
           SET like_count = GREATEST(like_count - 1, 0)
         WHERE post_id = OLD.post_id;
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$;

COMMENT ON FUNCTION update_post_like_count() IS
    'Trigger function: +1 / -1 on posts.like_count when a row enters / leaves likes.';