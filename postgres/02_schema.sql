-- postgres/02_schema.sql
-- Core relational schema: 8 tables in 3NF.
-- Depends on 01_types.sql (geo_location, is_valid_geo_location).
-- NO performance indexes here on purpose: Component C captures baseline
-- EXPLAIN plans first, then adds indexes in its own script.

-- 1. users: account identity
CREATE TABLE users (
    user_id       BIGINT GENERATED ALWAYS AS IDENTITY,
    username      VARCHAR(40)  NOT NULL,
    email         VARCHAR(255) NOT NULL,
    password_hash TEXT         NOT NULL,
    status        VARCHAR(15)  NOT NULL DEFAULT 'active',
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT pk_users          PRIMARY KEY (user_id),
    CONSTRAINT uq_users_username UNIQUE (username),
    CONSTRAINT uq_users_email    UNIQUE (email),
    CONSTRAINT chk_users_status  CHECK (status IN ('active','suspended','deleted'))
);

-- 2. profiles: 1-to-1 descriptive data (UNIQUE(user_id) enforces the 1:1)
CREATE TABLE profiles (
    profile_id BIGINT GENERATED ALWAYS AS IDENTITY,
    user_id    BIGINT       NOT NULL,
    full_name  TEXT,
    bio        TEXT,
    location   geo_location,
    interests  TEXT[]       NOT NULL DEFAULT '{}',
    CONSTRAINT pk_profiles          PRIMARY KEY (profile_id),
    CONSTRAINT uq_profiles_user     UNIQUE (user_id),
    CONSTRAINT fk_profiles_user     FOREIGN KEY (user_id)
                                    REFERENCES users(user_id) ON DELETE RESTRICT,
    CONSTRAINT chk_profiles_location CHECK (is_valid_geo_location(location))
);

-- 3. posts: main event table (Component C target: 100k-1M rows)
CREATE TABLE posts (
    post_id    BIGINT GENERATED ALWAYS AS IDENTITY,
    author_id  BIGINT      NOT NULL,
    content    TEXT        NOT NULL,
    visibility VARCHAR(12) NOT NULL DEFAULT 'public',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    like_count INTEGER     NOT NULL DEFAULT 0,
    CONSTRAINT pk_posts             PRIMARY KEY (post_id),
    CONSTRAINT fk_posts_author      FOREIGN KEY (author_id)
                                    REFERENCES users(user_id) ON DELETE RESTRICT,
    CONSTRAINT chk_posts_visibility CHECK (visibility IN ('public','followers','private')),
    CONSTRAINT chk_posts_like_count CHECK (like_count >= 0)
);

-- 4. comments
CREATE TABLE comments (
    comment_id BIGINT GENERATED ALWAYS AS IDENTITY,
    post_id    BIGINT      NOT NULL,
    user_id    BIGINT      NOT NULL,
    content    TEXT        NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT pk_comments      PRIMARY KEY (comment_id),
    CONSTRAINT fk_comments_post FOREIGN KEY (post_id)
                                REFERENCES posts(post_id) ON DELETE CASCADE,
    CONSTRAINT fk_comments_user FOREIGN KEY (user_id)
                                REFERENCES users(user_id) ON DELETE RESTRICT
);

-- 5. likes: join table, at most one like per (user, post)
CREATE TABLE likes (
    user_id    BIGINT      NOT NULL,
    post_id    BIGINT      NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT pk_likes      PRIMARY KEY (user_id, post_id),
    CONSTRAINT fk_likes_user FOREIGN KEY (user_id)
                             REFERENCES users(user_id) ON DELETE RESTRICT,
    CONSTRAINT fk_likes_post FOREIGN KEY (post_id)
                             REFERENCES posts(post_id) ON DELETE CASCADE
);

-- 6. follows: directed edge, follower_id FOLLOWS followed_id
--    Exported to Neo4j as (follower)-[:FOLLOWS]->(followed)
CREATE TABLE follows (
    follower_id BIGINT      NOT NULL,
    followed_id BIGINT      NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT pk_follows          PRIMARY KEY (follower_id, followed_id),
    CONSTRAINT fk_follows_follower FOREIGN KEY (follower_id)
                                   REFERENCES users(user_id) ON DELETE RESTRICT,
    CONSTRAINT fk_follows_followed FOREIGN KEY (followed_id)
                                   REFERENCES users(user_id) ON DELETE RESTRICT,
    CONSTRAINT chk_follows_no_self CHECK (follower_id <> followed_id)
);

-- 7. hashtags: vocabulary of unique tags
CREATE TABLE hashtags (
    hashtag_id BIGINT GENERATED ALWAYS AS IDENTITY,
    name       VARCHAR(80) NOT NULL,
    CONSTRAINT pk_hashtags      PRIMARY KEY (hashtag_id),
    CONSTRAINT uq_hashtags_name UNIQUE (name)
);

-- 8. post_hashtags: many-to-many between posts and hashtags
CREATE TABLE post_hashtags (
    post_id    BIGINT NOT NULL,
    hashtag_id BIGINT NOT NULL,
    CONSTRAINT pk_post_hashtags PRIMARY KEY (post_id, hashtag_id),
    CONSTRAINT fk_ph_post       FOREIGN KEY (post_id)
                                REFERENCES posts(post_id) ON DELETE CASCADE,
    CONSTRAINT fk_ph_hashtag    FOREIGN KEY (hashtag_id)
                                REFERENCES hashtags(hashtag_id) ON DELETE RESTRICT
);