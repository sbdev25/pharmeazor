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

-- runs CALL like_post and returns 'OK' or the SQLSTATE of the error
CREATE FUNCTION pg_temp.try_like(u BIGINT, p BIGINT)
RETURNS TEXT LANGUAGE plpgsql AS $$
BEGIN
    CALL like_post(u, p);
    RETURN 'OK';
EXCEPTION WHEN OTHERS THEN
    RETURN SQLSTATE;
END $$;

DO $$
DECLARE
    author BIGINT; fan BIGINT; fan2 BIGINT; follower BIGINT; stranger BIGINT;
    susp BIGINT; gone BIGINT;
    p_pub BIGINT; p_priv BIGINT; p_fol BIGINT;
    n_likes BIGINT; n_count BIGINT; n_live BIGINT;
BEGIN
    INSERT INTO users(username,email,password_hash) VALUES ('l_author','a@l.dz','x')   RETURNING user_id INTO author;
    INSERT INTO users(username,email,password_hash) VALUES ('l_fan','f@l.dz','x')      RETURNING user_id INTO fan;
    INSERT INTO users(username,email,password_hash) VALUES ('l_fan2','f2@l.dz','x')    RETURNING user_id INTO fan2;
    INSERT INTO users(username,email,password_hash) VALUES ('l_follower','fo@l.dz','x') RETURNING user_id INTO follower;
    INSERT INTO users(username,email,password_hash) VALUES ('l_stranger','s@l.dz','x') RETURNING user_id INTO stranger;
    INSERT INTO users(username,email,password_hash,status) VALUES ('l_susp','su@l.dz','x','suspended') RETURNING user_id INTO susp;
    INSERT INTO users(username,email,password_hash,status) VALUES ('l_gone','g@l.dz','x','deleted')    RETURNING user_id INTO gone;

    INSERT INTO posts(author_id,content,visibility) VALUES (author,'pub','public')    RETURNING post_id INTO p_pub;
    INSERT INTO posts(author_id,content,visibility) VALUES (author,'priv','private')  RETURNING post_id INTO p_priv;
    INSERT INTO posts(author_id,content,visibility) VALUES (author,'fol','followers') RETURNING post_id INTO p_fol;
    INSERT INTO follows(follower_id,followed_id) VALUES (follower, author);

    -- idempotence and counter
    PERFORM pg_temp.expect_text('1 first like succeeds', pg_temp.try_like(fan, p_pub), 'OK');
    SELECT like_count INTO n_count FROM posts WHERE post_id = p_pub;
    PERFORM pg_temp.expect_text('2 like_count is 1 after first like', n_count::TEXT, '1');

    PERFORM pg_temp.expect_text('3 duplicate call does not error', pg_temp.try_like(fan, p_pub), 'OK');
    SELECT count(*) INTO n_likes FROM likes WHERE post_id = p_pub;
    SELECT like_count INTO n_count FROM posts WHERE post_id = p_pub;
    PERFORM pg_temp.expect_text('4 duplicate: still 1 row in likes', n_likes::TEXT, '1');
    PERFORM pg_temp.expect_text('5 duplicate: like_count still 1',  n_count::TEXT, '1');

    PERFORM pg_temp.expect_text('6 second user succeeds', pg_temp.try_like(fan2, p_pub), 'OK');
    SELECT like_count INTO n_count FROM posts WHERE post_id = p_pub;
    PERFORM pg_temp.expect_text('7 like_count is 2', n_count::TEXT, '2');

    -- validation
    PERFORM pg_temp.expect_text('8 unknown user',          pg_temp.try_like(-1, p_pub),            'P0002');
    PERFORM pg_temp.expect_text('9 unknown post',          pg_temp.try_like(fan, -1),              'P0002');
    PERFORM pg_temp.expect_text('10 NULL user',            pg_temp.try_like(NULL, p_pub),          '22004');
    PERFORM pg_temp.expect_text('11 NULL post',            pg_temp.try_like(fan, NULL),            '22004');
    PERFORM pg_temp.expect_text('12 suspended user',       pg_temp.try_like(susp, p_pub),          '42501');
    PERFORM pg_temp.expect_text('13 deleted user',         pg_temp.try_like(gone, p_pub),          '42501');
    PERFORM pg_temp.expect_text('14 stranger, private post',      pg_temp.try_like(stranger, p_priv), '42501');
    PERFORM pg_temp.expect_text('15 author, own private post',    pg_temp.try_like(author, p_priv),   'OK');
    PERFORM pg_temp.expect_text('16 non-follower, followers-only', pg_temp.try_like(stranger, p_fol), '42501');
    PERFORM pg_temp.expect_text('17 follower, followers-only',     pg_temp.try_like(follower, p_fol), 'OK');

    SELECT count(*) INTO n_likes FROM likes WHERE user_id IN (susp, gone, stranger);
    PERFORM pg_temp.expect_text('18 rejected calls wrote nothing', n_likes::TEXT, '0');

    -- delete from likes decrements exactly once
    DELETE FROM likes WHERE user_id = fan AND post_id = p_pub;
    SELECT like_count INTO n_count FROM posts WHERE post_id = p_pub;
    PERFORM pg_temp.expect_text('19 deleting a like decrements once (2 -> 1)', n_count::TEXT, '1');

    -- counter equals live count
    SELECT g.likes INTO n_live FROM get_post_engagement(p_pub) g;
    SELECT like_count INTO n_count FROM posts WHERE post_id = p_pub;
    PERFORM pg_temp.expect_text('20 like_count = live COUNT', n_count::TEXT, n_live::TEXT);
END $$;

ROLLBACK;