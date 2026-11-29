-- postgres/01_types.sql
-- Object-relational layer: composite type + validation helper.
-- Executed first: 02_schema.sql depends on both objects.

-- 1. Composite type (exact definition frozen in the data contract)
CREATE TYPE geo_location AS (
    city      TEXT,
    country   TEXT,
    latitude  NUMERIC(9,6),
    longitude NUMERIC(9,6)
);

-- 2. Validator, used by a CHECK constraint on profiles.location (Step 2).
--    Rules:
--      * a NULL location (or all-NULL fields) is valid: location is optional
--      * latitude and longitude are both present or both absent
--      * latitude in [-90, 90], longitude in [-180, 180]
--    The function always returns TRUE or FALSE, never NULL, because a CHECK
--    constraint treats NULL ("unknown") as PASS, which would let bad data through.
CREATE OR REPLACE FUNCTION is_valid_geo_location(p_loc geo_location)
RETURNS BOOLEAN
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT p_loc IS NULL
        OR (
               ((p_loc).latitude IS NULL) = ((p_loc).longitude IS NULL)
           AND COALESCE((p_loc).latitude  BETWEEN  -90 AND  90, TRUE)
           AND COALESCE((p_loc).longitude BETWEEN -180 AND 180, TRUE)
           );
$$;

COMMENT ON TYPE geo_location IS
    'Structured location: city, country, WGS84 latitude/longitude. Validated via is_valid_geo_location().';