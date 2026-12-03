BEGIN;

DO $$
DECLARE
    a BIGINT; b BIGINT; p BIGINT;
    tests TEXT[][];
    i INT;
BEGIN
    -- valid baseline data (s2_ prefix: never collides with the reference seed)
    INSERT INTO users(username,email,password_hash) VALUES ('s2_alice','s2_alice@test.dz','x') RETURNING user_id INTO a;
    INSERT INTO users(username,email,password_hash) VALUES ('s2_bob','s2_bob@test.dz','x')     RETURNING user_id INTO b;
    INSERT INTO profiles(user_id,full_name,location,interests)
        VALUES (a,'Alice',ROW('Constantine','Algeria',36.365,6.6147)::geo_location,ARRAY['photography','databases']);
    INSERT INTO posts(author_id,content,visibility) VALUES (a,'hello','public') RETURNING post_id INTO p;
    INSERT INTO follows(follower_id,followed_id) VALUES (b,a);

    tests := ARRAY[
      ARRAY['invalid users.status',
            $q$INSERT INTO users(username,email,password_hash,status) VALUES ('s2_c1','s2_c1@t.dz','x','banned')$q$],
      ARRAY['invalid posts.visibility',
            format($q$INSERT INTO posts(author_id,content,visibility) VALUES (%s,'x','secret')$q$, a)],
      ARRAY['self-follow',
            format($q$INSERT INTO follows(follower_id,followed_id) VALUES (%s,%s)$q$, a, a)],
      ARRAY['duplicate username',
            $q$INSERT INTO users(username,email,password_hash) VALUES ('s2_alice','s2_other@t.dz','x')$q$],
      ARRAY['duplicate email',
            $q$INSERT INTO users(username,email,password_hash) VALUES ('s2_other','s2_alice@test.dz','x')$q$],
      ARRAY['second profile for same user',
            format($q$INSERT INTO profiles(user_id,full_name) VALUES (%s,'Again')$q$, a)],
      ARRAY['duplicate follow pair',
            format($q$INSERT INTO follows(follower_id,followed_id) VALUES (%s,%s)$q$, b, a)],
      ARRAY['negative like_count',
            format($q$INSERT INTO posts(author_id,content,like_count) VALUES (%s,'x',-1)$q$, a)],
      ARRAY['out-of-range latitude',
            format($q$INSERT INTO profiles(user_id,location) VALUES (%s,ROW('X','Y',91,10)::geo_location)$q$, b)],
      ARRAY['comment on missing post (FK)',
            format($q$INSERT INTO comments(post_id,user_id,content) VALUES (-1,%s,'x')$q$, a)],
      ARRAY['comment with NULL content',
            format($q$INSERT INTO comments(post_id,user_id,content) VALUES (%s,%s,NULL)$q$, p, a)],
      ARRAY['manual identity value',
            $q$INSERT INTO users(user_id,username,email,password_hash) VALUES (999999,'s2_z','s2_z@t.dz','x')$q$]
    ];

    FOR i IN 1..array_length(tests,1) LOOP
        BEGIN
            EXECUTE tests[i][2];
            RAISE NOTICE 'FAIL (was accepted): %', tests[i][1];
        EXCEPTION WHEN check_violation OR unique_violation OR foreign_key_violation
                    OR not_null_violation OR generated_always THEN
            RAISE NOTICE 'PASS (rejected): % -> %', tests[i][1], SQLERRM;
        END;
    END LOOP;

    -- ON DELETE CASCADE: deleting a post removes its comments
    INSERT INTO comments(post_id,user_id,content) VALUES (p,b,'nice');
    DELETE FROM posts WHERE post_id = p;
    IF (SELECT count(*) FROM comments WHERE post_id = p) = 0 THEN
        RAISE NOTICE 'PASS: cascade removed comments of deleted post';
    ELSE
        RAISE NOTICE 'FAIL: comments survived post deletion';
    END IF;
END $$;

-- composite type and array containment (restricted to this test's own user)
SELECT u.username, (pr.location).city AS city
FROM profiles pr JOIN users u USING (user_id)
WHERE pr.interests @> ARRAY['photography']::text[]
  AND u.username LIKE 's2\_%';

ROLLBACK;
