BEGIN;

CREATE FUNCTION pg_temp.expect_int(label TEXT, got BIGINT, want BIGINT)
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
    u1 BIGINT; u2 BIGINT; u3 BIGINT; p BIGINT;
    n BIGINT;
BEGIN
    INSERT INTO users(username,email,password_hash) VALUES ('k1','k1@t.dz','x') RETURNING user_id INTO u1;
    INSERT INTO users(username,email,password_hash) VALUES ('k2','k2@t.dz','x') RETURNING user_id INTO u2;
    INSERT INTO users(username,email,password_hash) VALUES ('k3','k3@t.dz','x') RETURNING user_id INTO u3;
    INSERT INTO posts(author_id,content) VALUES (u1,'p') RETURNING post_id INTO p;

    SELECT like_count INTO n FROM posts WHERE post_id = p;
    PERFORM pg_temp.expect_int('1 new post starts at 0', n, 0);

    INSERT INTO likes(user_id,post_id) VALUES (u2,p);
    SELECT like_count INTO n FROM posts WHERE post_id = p;
    PERFORM pg_temp.expect_int('2 first like -> 1', n, 1);

    INSERT INTO likes(user_id,post_id) VALUES (u2,p) ON CONFLICT (user_id,post_id) DO NOTHING;
    SELECT like_count INTO n FROM posts WHERE post_id = p;
    PERFORM pg_temp.expect_int('3 duplicate (ON CONFLICT DO NOTHING) -> still 1', n, 1);

    BEGIN
        INSERT INTO likes(user_id,post_id) VALUES (u2,p);   -- plain duplicate must fail
        RAISE NOTICE 'FAIL: 4 plain duplicate was accepted';
    EXCEPTION WHEN unique_violation THEN
        SELECT like_count INTO n FROM posts WHERE post_id = p;
        PERFORM pg_temp.expect_int('4 plain duplicate rejected, counter unchanged (1)', n, 1);
    END;

    INSERT INTO likes(user_id,post_id) VALUES (u3,p);
    SELECT like_count INTO n FROM posts WHERE post_id = p;
    PERFORM pg_temp.expect_int('5 second user -> 2', n, 2);

    DELETE FROM likes WHERE user_id = u2 AND post_id = p;
    SELECT like_count INTO n FROM posts WHERE post_id = p;
    PERFORM pg_temp.expect_int('6 delete one like -> 1', n, 1);

    DELETE FROM likes WHERE user_id = u2 AND post_id = p;   -- row no longer exists
    SELECT like_count INTO n FROM posts WHERE post_id = p;
    PERFORM pg_temp.expect_int('7 deleting a missing like changes nothing (1)', n, 1);

    INSERT INTO likes(user_id,post_id) VALUES (u1,p), (u2,p);   -- one statement, two rows
    SELECT like_count INTO n FROM posts WHERE post_id = p;
    PERFORM pg_temp.expect_int('8 multi-row insert fires per row -> 3', n, 3);

    SELECT g.likes INTO n FROM get_post_engagement(p) g;
    PERFORM pg_temp.expect_int('9 like_count equals live COUNT from get_post_engagement',
                               (SELECT like_count FROM posts WHERE post_id = p), n);

    DELETE FROM posts WHERE post_id = p;    -- cascade removes likes; trigger must not error
    SELECT count(*) INTO n FROM likes WHERE post_id = p;
    PERFORM pg_temp.expect_int('10 post delete cascades likes without trigger error', n, 0);
END $$;

-- both triggers attached and enabled ('O' = enabled)
SELECT tgname, tgenabled
FROM pg_trigger
WHERE tgrelid = 'likes'::regclass AND NOT tgisinternal
ORDER BY tgname;

ROLLBACK;