BEGIN;
\i postgres/01_types.sql

SELECT is_valid_geo_location(ROW('Constantine','Algeria', 36.365, 6.6147)::geo_location) AS valid_ok,      -- t
       is_valid_geo_location(ROW('X','Y', 91, 10)::geo_location)                           AS bad_lat,       -- f
       is_valid_geo_location(ROW('X','Y', 10, 181)::geo_location)                          AS bad_lon,       -- f
       is_valid_geo_location(ROW('X','Y', 10, NULL)::geo_location)                         AS lat_only,      -- f
       is_valid_geo_location(ROW('Algiers','Algeria', NULL, NULL)::geo_location)           AS city_only,     -- t
       is_valid_geo_location(NULL)                                                         AS null_loc;      -- t

-- Field access: parentheses around the column/value are mandatory
SELECT (ROW('Constantine','Algeria',36.365,6.6147)::geo_location).city;

ROLLBACK;