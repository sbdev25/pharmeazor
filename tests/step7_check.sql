BEGIN;

-- ===== owner setup (owner bypasses RLS) ====================================
DO $$
DECLARE
    alice BIGINT; bob BIGINT; carol BIGINT;
    p_pub BIGINT; p_fol BIGINT; p_priv BIGINT;
BEGIN
    INSERT INTO users(username,email,password_hash) VALUES ('s7_alice','a@s7.dz','x') RETURNING user_id INTO alice;
    INSERT INTO users(username,email,password_hash) VALUES ('s7_bob','b@s7.dz','x')   RETURNING user_id INTO bob;
    INSERT INTO users(username,email,password_hash) VALUES ('s7_carol','c@s7.dz','x') RETURNING user_id INTO carol;

    INSERT INTO posts(author_id,content,visibility) VALUES (alice,'s7 pub','public')    RETURNING post_id INTO p_pub;
    INSERT INTO posts(author_id,content,visibility) VALUES (alice,'s7 fol','followers') RETURNING post_id INTO p_fol;
    INSERT INTO posts(author_id,content,visibility) VALUES (alice,'s7 priv','private')  RETURNING post_id INTO p_priv;
    INSERT INTO posts(author_id,content,visibility) VALUES (bob,'s7 bob post','public');
    INSERT INTO follows(follower_id,followed_id) VALUES (bob, alice);   -- bob FOLLOWS alice

    PERFORM set_config('s7.alice', alice::text, true);
    PERFORM set_config('s7.bob',   bob::text,   true);
    PERFORM set_config('s7.carol', carol::text, true);
    PERFORM set_config('s7.pub',   p_pub::text, true);
    PERFORM set_config('s7.fol',   p_fol::text, true);
    PERFORM set_config('s7.priv',  p_priv::text, true);
END $$;

-- ===== catalog checks (owner) ==============================================
DO $$
DECLARE n BIGINT; b BOOLEAN; alice BIGINT := current_setting('s7.alice')::BIGINT;
BEGIN
    SELECT count(*) INTO n FROM pg_roles
     WHERE rolname IN ('social_read','social_write','social_admin')
       AND NOT rolcanlogin AND NOT rolsuper AND NOT rolbypassrls;
    RAISE NOTICE '%: C1 three NOLOGIN, non-superuser, non-bypass roles (got %)', CASE WHEN n = 3 THEN 'PASS' ELSE 'FAIL' END, n;

    SELECT relrowsecurity AND NOT relforcerowsecurity INTO b FROM pg_class WHERE oid = 'posts'::regclass;
    RAISE NOTICE '%: C2 RLS enabled on posts and not forced (got %)', CASE WHEN b THEN 'PASS' ELSE 'FAIL' END, b;

    SELECT count(*) INTO n FROM pg_policies WHERE tablename = 'posts';
    RAISE NOTICE '%: C3 six policies on posts (got %)', CASE WHEN n = 6 THEN 'PASS' ELSE 'FAIL' END, n;

    SELECT prosecdef INTO b FROM pg_proc WHERE proname = 'update_post_like_count';
    RAISE NOTICE '%: C4 trigger function is SECURITY DEFINER (got %)', CASE WHEN b THEN 'PASS' ELSE 'FAIL' END, b;

    SELECT NOT EXISTS (SELECT 1 FROM pg_proc p, aclexplode(p.proacl) a
                        WHERE p.proname = 'like_post' AND a.grantee = 0) INTO b;
    RAISE NOTICE '%: C5 like_post not executable by PUBLIC (got %)', CASE WHEN b THEN 'PASS' ELSE 'FAIL' END, b;

    SELECT count(*) INTO n FROM posts WHERE author_id = alice;
    RAISE NOTICE '%: C6 owner bypasses RLS and sees all 3 of alice''s posts (got %)', CASE WHEN n = 3 THEN 'PASS' ELSE 'FAIL' END, n;
END $$;

-- ===== social_read =========================================================
SET ROLE social_read;
DO $$
DECLARE alice BIGINT := current_setting('s7.alice')::BIGINT;
        pub   BIGINT := current_setting('s7.pub')::BIGINT;
        n BIGINT;
BEGIN
    PERFORM set_config('app.user_id', '', true);

    SELECT count(*) INTO n FROM posts WHERE author_id = alice;
    RAISE NOTICE '%: R1 no user context: sees only the 1 public post (got %)', CASE WHEN n = 1 THEN 'PASS' ELSE 'FAIL' END, n;

    SELECT count(*) INTO n FROM public_post_feed WHERE author_id = alice;
    RAISE NOTICE '%: R2 public_post_feed readable, 1 row (got %)', CASE WHEN n = 1 THEN 'PASS' ELSE 'FAIL' END, n;

    BEGIN PERFORM 1 FROM user_engagement_summary LIMIT 1;
          RAISE NOTICE 'PASS: R3 materialized view readable';
    EXCEPTION WHEN OTHERS THEN RAISE NOTICE 'FAIL: R3 materialized view not readable (%)', SQLERRM; END;

    BEGIN INSERT INTO posts(author_id,content) VALUES (alice,'nope');
          RAISE NOTICE 'FAIL: R4 INSERT allowed for social_read';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: R4 no INSERT privilege'; END;

    BEGIN PERFORM email FROM users LIMIT 1;
          RAISE NOTICE 'FAIL: R5 email readable';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: R5 users.email is not readable'; END;

    BEGIN PERFORM 1 FROM comments LIMIT 1;
          RAISE NOTICE 'FAIL: R6 comments readable';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: R6 comments are not readable'; END;

    BEGIN CALL like_post(alice, pub);
          RAISE NOTICE 'FAIL: R7 like_post callable by social_read';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: R7 like_post not executable'; END;

    PERFORM set_config('app.user_id', alice::text, true);
    SELECT count(*) INTO n FROM posts WHERE author_id = alice;
    RAISE NOTICE '%: R8 as alice: sees own 3 posts (got %)', CASE WHEN n = 3 THEN 'PASS' ELSE 'FAIL' END, n;
END $$;
RESET ROLE;

-- ===== social_write ========================================================
SET ROLE social_write;
DO $$
DECLARE alice BIGINT := current_setting('s7.alice')::BIGINT;
        bob   BIGINT := current_setting('s7.bob')::BIGINT;
        carol BIGINT := current_setting('s7.carol')::BIGINT;
        pub   BIGINT := current_setting('s7.pub')::BIGINT;
        fol   BIGINT := current_setting('s7.fol')::BIGINT;
        priv  BIGINT := current_setting('s7.priv')::BIGINT;
        n BIGINT; rc BIGINT;
BEGIN
    -- visibility by acting user
    PERFORM set_config('app.user_id', bob::text, true);
    SELECT count(*) INTO n FROM posts WHERE author_id = alice;
    RAISE NOTICE '%: W1 bob (follower) sees alice public + followers-only = 2 (got %)', CASE WHEN n = 2 THEN 'PASS' ELSE 'FAIL' END, n;

    PERFORM set_config('app.user_id', carol::text, true);
    SELECT count(*) INTO n FROM posts WHERE author_id = alice;
    RAISE NOTICE '%: W2 carol (stranger) sees only the public post = 1 (got %)', CASE WHEN n = 1 THEN 'PASS' ELSE 'FAIL' END, n;

    PERFORM set_config('app.user_id', '', true);
    SELECT count(*) INTO n FROM posts WHERE author_id = alice;
    RAISE NOTICE '%: W3 no user context sees only public = 1 (got %)', CASE WHEN n = 1 THEN 'PASS' ELSE 'FAIL' END, n;

    -- writes as bob
    PERFORM set_config('app.user_id', bob::text, true);

    BEGIN INSERT INTO posts(author_id,content,visibility) VALUES (bob,'s7 inserted','public');
          RAISE NOTICE 'PASS: W4 bob can post as himself';
    EXCEPTION WHEN OTHERS THEN RAISE NOTICE 'FAIL: W4 bob cannot post as himself (%)', SQLERRM; END;

    BEGIN INSERT INTO posts(author_id,content,visibility) VALUES (alice,'forged','public');
          RAISE NOTICE 'FAIL: W5 bob posted as alice';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: W5 posting as another user blocked by RLS'; END;

    UPDATE posts SET content = 'hacked' WHERE author_id = alice;
    GET DIAGNOSTICS rc = ROW_COUNT;
    RAISE NOTICE '%: W6 updating alice''s posts affects 0 rows (got %)', CASE WHEN rc = 0 THEN 'PASS' ELSE 'FAIL' END, rc;

    UPDATE posts SET content = 'edited' WHERE content = 's7 bob post';
    GET DIAGNOSTICS rc = ROW_COUNT;
    RAISE NOTICE '%: W7 bob can edit his own post, 1 row (got %)', CASE WHEN rc = 1 THEN 'PASS' ELSE 'FAIL' END, rc;

    BEGIN UPDATE posts SET like_count = 999 WHERE content = 'edited';
          RAISE NOTICE 'FAIL: W8 like_count editable';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: W8 like_count cannot be edited directly'; END;

    BEGIN UPDATE posts SET author_id = alice WHERE content = 'edited';
          RAISE NOTICE 'FAIL: W9 author_id editable';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: W9 author_id cannot be edited'; END;

    DELETE FROM posts WHERE author_id = alice;
    GET DIAGNOSTICS rc = ROW_COUNT;
    RAISE NOTICE '%: W10 deleting alice''s posts affects 0 rows (got %)', CASE WHEN rc = 0 THEN 'PASS' ELSE 'FAIL' END, rc;

    DELETE FROM posts WHERE content = 's7 inserted';
    GET DIAGNOSTICS rc = ROW_COUNT;
    RAISE NOTICE '%: W11 bob can delete his own post, 1 row (got %)', CASE WHEN rc = 1 THEN 'PASS' ELSE 'FAIL' END, rc;

    BEGIN DELETE FROM users WHERE username = 'nobody';
          RAISE NOTICE 'FAIL: W12 DELETE on users allowed';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: W12 no DELETE on users (soft-delete only)'; END;

    BEGIN TRUNCATE likes;
          RAISE NOTICE 'FAIL: W13 TRUNCATE allowed';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: W13 no TRUNCATE'; END;

    BEGIN UPDATE likes SET created_at = now();
          RAISE NOTICE 'FAIL: W14 UPDATE on likes allowed';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: W14 no UPDATE on likes'; END;

    BEGIN REFRESH MATERIALIZED VIEW user_engagement_summary;
          RAISE NOTICE 'FAIL: W15 refresh allowed';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: W15 only the owner can refresh the materialized view'; END;

    -- features that must keep working under RLS
    BEGIN INSERT INTO profiles(user_id,full_name,location,interests)
          VALUES (bob,'Bob',ROW('Constantine','Algeria',36.365,6.6147)::geo_location, ARRAY['photography']);
          RAISE NOTICE 'PASS: W16 profile insert works (CHECK function executes, composite + array)';
    EXCEPTION WHEN OTHERS THEN RAISE NOTICE 'FAIL: W16 profile insert failed (%)', SQLERRM; END;

    BEGIN INSERT INTO users(username,email,password_hash) VALUES ('s7_new','n@s7.dz','x');
          RAISE NOTICE 'PASS: W17 user insert works (identity needs no sequence privilege)';
    EXCEPTION WHEN OTHERS THEN RAISE NOTICE 'FAIL: W17 user insert failed (%)', SQLERRM; END;

    -- like_post under RLS: the counter must still move
    BEGIN CALL like_post(bob, pub);
          SELECT like_count INTO n FROM posts WHERE post_id = pub;
          RAISE NOTICE '%: W18 like_post on alice''s public post; counter = 1 under RLS (got %)', CASE WHEN n = 1 THEN 'PASS' ELSE 'FAIL' END, n;
    EXCEPTION WHEN OTHERS THEN RAISE NOTICE 'FAIL: W18 like_post failed (%)', SQLERRM; END;

    BEGIN CALL like_post(bob, fol);
          SELECT like_count INTO n FROM posts WHERE post_id = fol;
          RAISE NOTICE '%: W19 follower likes followers-only post; counter = 1 (got %)', CASE WHEN n = 1 THEN 'PASS' ELSE 'FAIL' END, n;
    EXCEPTION WHEN OTHERS THEN RAISE NOTICE 'FAIL: W19 like_post failed (%)', SQLERRM; END;

    BEGIN CALL like_post(bob, priv);
          RAISE NOTICE 'FAIL: W20 bob liked alice''s private post';
    EXCEPTION WHEN OTHERS THEN
          RAISE NOTICE '%: W20 private post of another user cannot be liked (%)', CASE WHEN SQLSTATE IN ('P0002','42501') THEN 'PASS' ELSE 'FAIL' END, SQLSTATE;
    END;

    BEGIN SELECT g.likes INTO n FROM get_post_engagement(pub) g;
          RAISE NOTICE '%: W21 get_post_engagement works for social_write (got %)', CASE WHEN n = 1 THEN 'PASS' ELSE 'FAIL' END, n;
    EXCEPTION WHEN OTHERS THEN RAISE NOTICE 'FAIL: W21 get_post_engagement failed (%)', SQLERRM; END;

    PERFORM set_config('app.user_id', carol::text, true);
    BEGIN CALL like_post(carol, fol);
          RAISE NOTICE 'FAIL: W22 stranger liked a followers-only post';
    EXCEPTION WHEN OTHERS THEN
          RAISE NOTICE '%: W22 non-follower cannot like followers-only post (%)', CASE WHEN SQLSTATE IN ('P0002','42501') THEN 'PASS' ELSE 'FAIL' END, SQLSTATE;
    END;
END $$;
RESET ROLE;

-- ===== social_admin ========================================================
SET ROLE social_admin;
DO $$
DECLARE alice BIGINT := current_setting('s7.alice')::BIGINT;
        n BIGINT; rc BIGINT;
BEGIN
    PERFORM set_config('app.user_id', '', true);
    SELECT count(*) INTO n FROM posts WHERE author_id = alice;
    RAISE NOTICE '%: A1 admin sees all 3 of alice''s posts via its policy (got %)', CASE WHEN n = 3 THEN 'PASS' ELSE 'FAIL' END, n;

    UPDATE posts SET content = 'admin edit' WHERE content = 's7 priv';
    GET DIAGNOSTICS rc = ROW_COUNT;
    RAISE NOTICE '%: A2 admin can edit any post (got % row)', CASE WHEN rc = 1 THEN 'PASS' ELSE 'FAIL' END, rc;

    BEGIN PERFORM email FROM users LIMIT 1;
          RAISE NOTICE 'PASS: A3 admin can read users.email';
    EXCEPTION WHEN OTHERS THEN RAISE NOTICE 'FAIL: A3 admin cannot read users.email'; END;

    BEGIN EXECUTE 'CREATE TABLE s7_forbidden(x int)';
          RAISE NOTICE 'FAIL: A4 admin created a table';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: A4 admin has no DDL rights'; END;

    BEGIN TRUNCATE likes;
          RAISE NOTICE 'FAIL: A5 admin truncated likes';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: A5 TRUNCATE on likes was revoked from admin'; END;
END $$;
RESET ROLE;

-- ===== REVOKE demonstration (owner revokes, role is blocked, grant restores) ===
REVOKE INSERT ON hashtags FROM social_write;
SET ROLE social_write;
DO $$
BEGIN
    BEGIN INSERT INTO hashtags(name) VALUES ('s7tag');
          RAISE NOTICE 'FAIL: V1 INSERT still allowed after REVOKE';
    EXCEPTION WHEN insufficient_privilege THEN RAISE NOTICE 'PASS: V1 after REVOKE INSERT the role is blocked'; END;
END $$;
RESET ROLE;

GRANT INSERT ON hashtags TO social_write;
SET ROLE social_write;
DO $$
BEGIN
    BEGIN INSERT INTO hashtags(name) VALUES ('s7tag');
          RAISE NOTICE 'PASS: V2 after GRANT INSERT it works again';
    EXCEPTION WHEN OTHERS THEN RAISE NOTICE 'FAIL: V2 INSERT still blocked (%)', SQLERRM; END;
END $$;
RESET ROLE;

ROLLBACK;