BEGIN;

CREATE FUNCTION pg_temp.expect_text(label TEXT, got TEXT, want TEXT)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    IF got IS NOT DISTINCT FROM want THEN
        RAISE NOTICE 'PASS: % (got %)', label, got;
    ELSE
        RAISE NOTICE 'FAIL: % (got %, wanted %)', label, got, want;
    END IF;
END $$;

DO $$
DECLARE
    author BIGINT; fan BIGINT; fan2 BIGINT; idle BIGINT; susp BIGINT;
    p_pub BIGINT; p_priv BIGINT; p_fol BIGINT; p_susp BIGINT;
    n TEXT;
BEGIN
    INSERT INTO users(username,email,password_hash) VALUES ('v_author','a@v.dz','x') RETURNING user_id INTO author;
    INSERT INTO users(username,email,password_hash) VALUES ('v_fan','f@v.dz','x')    RETURNING user_id INTO fan;
    INSERT INTO users(username,email,password_hash) VALUES ('v_fan2','f2@v.dz','x')  RETURNING user_id INTO fan2;
    INSERT INTO users(username,email,password_hash) VALUES ('v_idle','i@v.dz','x')   RETURNING user_id INTO idle;
    INSERT INTO users(username,email,password_hash,status) VALUES ('v_susp','s@v.dz','x','suspended') RETURNING user_id INTO susp;

    INSERT INTO posts(author_id,content,visibility) VALUES (author,'pub','public')    RETURNING post_id INTO p_pub;
    INSERT INTO posts(author_id,content,visibility) VALUES (author,'priv','private')  RETURNING post_id INTO p_priv;
    INSERT INTO posts(author_id,content,visibility) VALUES (author,'fol','followers') RETURNING post_id INTO p_fol;
    INSERT INTO posts(author_id,content,visibility) VALUES (susp,'pub by suspended','public') RETURNING post_id INTO p_susp;

    -- ordinary view
    SELECT count(*)::TEXT INTO n FROM public_post_feed WHERE author_id IN (author, susp);
    PERFORM pg_temp.expect_text('1 view shows only the 1 public post of an active author', n, '1');

    SELECT count(*)::TEXT INTO n FROM public_post_feed WHERE post_id IN (p_priv, p_fol, p_susp);
    PERFORM pg_temp.expect_text('2 private, followers-only and suspended-author posts are hidden', n, '0');

    SELECT count(*)::TEXT INTO n
    FROM information_schema.columns
    WHERE table_name = 'public_post_feed' AND column_name IN ('email','password_hash');
    PERFORM pg_temp.expect_text('3 view exposes no email or password_hash', n, '0');

    SELECT ('security_invoker=true' = ANY(reloptions))::TEXT INTO n
    FROM pg_class WHERE oid = 'public_post_feed'::regclass;
    PERFORM pg_temp.expect_text('4 view has security_invoker = true', n, 'true');

    -- activity for the materialized view: p_pub gets 2 likes and 3 comments
    INSERT INTO likes(user_id,post_id) VALUES (fan,p_pub), (fan2,p_pub);
    INSERT INTO comments(post_id,user_id,content)
        VALUES (p_pub,fan,'c1'), (p_pub,fan2,'c2'), (p_pub,author,'c3');

    -- stale: the view was filled before this data existed
    SELECT count(*)::TEXT INTO n FROM user_engagement_summary WHERE user_id = author;
    PERFORM pg_temp.expect_text('5 STALE: new user is absent before REFRESH', n, '0');

    REFRESH MATERIALIZED VIEW user_engagement_summary;

    SELECT post_count::TEXT INTO n FROM user_engagement_summary WHERE user_id = author;
    PERFORM pg_temp.expect_text('6 REFRESHED: post_count = 3', n, '3');
    SELECT likes_received::TEXT INTO n FROM user_engagement_summary WHERE user_id = author;
    PERFORM pg_temp.expect_text('7 REFRESHED: likes_received = 2 (no fan-out)', n, '2');
    SELECT comment_count::TEXT INTO n FROM user_engagement_summary WHERE user_id = author;
    PERFORM pg_temp.expect_text('8 REFRESHED: comment_count = 3 (no fan-out)', n, '3');

    SELECT (post_count = 0 AND likes_received = 0 AND comment_count = 0)::TEXT INTO n
    FROM user_engagement_summary WHERE user_id = idle;
    PERFORM pg_temp.expect_text('9 user with no activity appears with zeros', n, 'true');

    -- agrees with the raw tables
    SELECT (s.likes_received = (SELECT count(*) FROM likes l JOIN posts p USING (post_id) WHERE p.author_id = author)
        AND s.comment_count  = (SELECT count(*) FROM comments c JOIN posts p USING (post_id) WHERE p.author_id = author))::TEXT
      INTO n FROM user_engagement_summary s WHERE s.user_id = author;
    PERFORM pg_temp.expect_text('10 summary equals raw COUNT(*) queries', n, 'true');

    -- stale again after new data
    INSERT INTO comments(post_id,user_id,content) VALUES (p_pub,fan,'late comment');
    SELECT comment_count::TEXT INTO n FROM user_engagement_summary WHERE user_id = author;
    PERFORM pg_temp.expect_text('11 STALE again: comment_count still 3 after a new comment', n, '3');
END $$;

ROLLBACK;