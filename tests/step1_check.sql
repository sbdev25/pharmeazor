-- Step 1 check: geo_location composite type and its validator (read-only).
DO $$
BEGIN
    RAISE NOTICE '%: 1 valid Constantine coordinates accepted',
        CASE WHEN is_valid_geo_location(ROW('Constantine','Algeria',36.365,6.6147)::geo_location)
             THEN 'PASS' ELSE 'FAIL' END;
    RAISE NOTICE '%: 2 latitude 91 rejected',
        CASE WHEN NOT is_valid_geo_location(ROW('X','Y',91,10)::geo_location)
             THEN 'PASS' ELSE 'FAIL' END;
    RAISE NOTICE '%: 3 longitude 181 rejected',
        CASE WHEN NOT is_valid_geo_location(ROW('X','Y',10,181)::geo_location)
             THEN 'PASS' ELSE 'FAIL' END;
    RAISE NOTICE '%: 4 latitude without longitude rejected',
        CASE WHEN NOT is_valid_geo_location(ROW('X','Y',10,NULL)::geo_location)
             THEN 'PASS' ELSE 'FAIL' END;
    RAISE NOTICE '%: 5 city only (no coordinates) accepted',
        CASE WHEN is_valid_geo_location(ROW('Algiers','Algeria',NULL,NULL)::geo_location)
             THEN 'PASS' ELSE 'FAIL' END;
    RAISE NOTICE '%: 6 NULL location accepted',
        CASE WHEN is_valid_geo_location(NULL)
             THEN 'PASS' ELSE 'FAIL' END;
    RAISE NOTICE '%: 7 composite field access (value).city works',
        CASE WHEN (ROW('Constantine','Algeria',36.365,6.6147)::geo_location).city = 'Constantine'
             THEN 'PASS' ELSE 'FAIL' END;
END $$;
