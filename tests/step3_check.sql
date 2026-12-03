BEGIN;

-- helper that prints PASS/FAIL (temporary: disappears with the session)
CREATE FUNCTION pg_temp.expect(label TEXT, got BOOLEAN, want BOOLEAN)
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
    author BIGINT; follower BIGINT; stranger BIGINT; rev BIGINT;
    p_pub BIGINT; p_priv BIGINT; p_fol BIGINT;
    l BIGINT; c BIGINT; raw_l BIGINT; raw_c BIGINT;
BEGIN
    INSERT INTO users(username,email,password_hash) VALUES ('t_author','a@t.dz','x')   RETURNING user_id INTO author;
    INSERT INTO users(username,email,password_hash) VALUES ('t_follower','f@t.dz','x') RETURNING user_id INTO follower;
    INSERT INTO users(username,email,password_hash) VALUES ('t_stranger','s@t.dz','x') RETURNING user_id INTO stranger;
    INSERT INTO users(username,email,password_hash) VALUES ('t_reverse','r@t.dz','x')  RETURNING user_id INTO rev;

    INSERT INTO posts(author_id,content,visibility) VALUES (author,'pub','public')       RETURNING post_id INTO p_pub;
    INSERT INTO posts(author_id,content,visibility) VALUES (author,'priv','private')     RETURNING post_id INTO p_priv;
    INSERT INTO posts(author_id,content,visibility) VALUES (author,'fol','followers')    RETURNING post_id INTO p_fol;

    INSERT INTO follows(follower_id,followed_id) VALUES (follower, author);  -- follower FOLLOWS author
    INSERT INTO follows(follower_id,followed_id) VALUES (author, rev);       -- author follows rev (reverse direction)

    -- the 6 required can_view_post cases
    PERFORM pg_temp.expect('1 public post, stranger',            can_view_post(stranger, p_pub),  TRUE);
    PERFORM pg_temp.expect('2 own private post, author',         can_view_post(author,   p_priv), TRUE);
    PERFORM pg_temp.expect('3 other''s private post, stranger',  can_view_post(stranger, p_priv), FALSE);
    PERFORM pg_temp.expect('4 followers-only, follower',         can_view_post(follower, p_fol),  TRUE);
    PERFORM pg_temp.expect('5 followers-only, non-follower',     can_view_post(stranger, p_fol),  FALSE);
    PERFORM pg_temp.expect('6 nonexistent post',                 can_view_post(author,   -1),     FALSE);

    -- extra edge cases
    PERFORM pg_temp.expect('7 NULL viewer, public post',         can_view_post(NULL, p_pub),      TRUE);
    PERFORM pg_temp.expect('8 NULL viewer, followers-only',      can_view_post(NULL, p_fol),      FALSE);
    PERFORM pg_temp.expect('9 author, own followers-only',       can_view_post(author, p_fol),    TRUE);
    PERFORM pg_temp.expect('10 reverse follow (author follows viewer) grants nothing',
                           can_view_post(rev, p_fol), FALSE);
    PERFORM pg_temp.expect('11 follower, private post',          can_view_post(follower, p_priv), FALSE);

    -- get_post_engagement vs raw COUNT(*)
    INSERT INTO likes(user_id,post_id) VALUES (follower,p_pub), (stranger,p_pub);
    INSERT INTO comments(post_id,user_id,content)
        VALUES (p_pub,follower,'c1'), (p_pub,stranger,'c2'), (p_pub,author,'c3');

    SELECT g.likes, g.comments INTO l, c FROM get_post_engagement(p_pub) g;
    SELECT count(*) INTO raw_l FROM likes    WHERE post_id = p_pub;
    SELECT count(*) INTO raw_c FROM comments WHERE post_id = p_pub;
    PERFORM pg_temp.expect('12 engagement likes = raw COUNT (2)',    l = raw_l AND l = 2, TRUE);
    PERFORM pg_temp.expect('13 engagement comments = raw COUNT (3)', c = raw_c AND c = 3, TRUE);

    SELECT g.likes, g.comments INTO l, c FROM get_post_engagement(-1) g;
    PERFORM pg_temp.expect('14 engagement of nonexistent post = (0,0)', l = 0 AND c = 0, TRUE);
END $$;

-- trigger function exists (triggers are attached in Step 4)
SELECT proname, prorettype::regtype AS returns
FROM pg_proc
WHERE proname IN ('can_view_post','get_post_engagement','update_post_like_count')
ORDER BY proname;

ROLLBACK;