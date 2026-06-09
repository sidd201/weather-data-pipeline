-- ================================================================
-- Weather Data Pipeline — Analytical Queries
-- Run against: weather_db.sqlite
-- ================================================================


-- ── Query 1: Latest reading for each city ────────────────────────
-- Shows the most recent snapshot per city
SELECT
    city_name,
    temp_celsius,
    feels_like_celsius,
    humidity_pct,
    weather_description,
    heat_category,
    wind_speed_mps,
    fetched_at_utc
FROM weather_readings
WHERE fetched_at_utc = (
    SELECT MAX(fetched_at_utc)
    FROM weather_readings AS w2
    WHERE w2.city_name = weather_readings.city_name
)
ORDER BY temp_celsius DESC;


-- ── Query 2: City temperature comparison ─────────────────────────
-- Which city is hottest / coldest right now?
SELECT
    city_name,
    ROUND(temp_celsius, 1)          AS temp_c,
    ROUND(feels_like_celsius, 1)    AS feels_like_c,
    ROUND(feels_like_delta, 1)      AS feels_vs_actual,
    humidity_pct                    AS humidity_pct,
    heat_category
FROM weather_readings
GROUP BY city_name
HAVING fetched_at_utc = MAX(fetched_at_utc)
ORDER BY temp_celsius DESC;


-- ── Query 3: Heat category distribution ──────────────────────────
-- How many cities fall in each heat band?
SELECT
    heat_category,
    COUNT(DISTINCT city_name) AS city_count,
    GROUP_CONCAT(city_name)   AS cities,
    ROUND(AVG(temp_celsius), 1) AS avg_temp_c
FROM weather_readings
GROUP BY heat_category
ORDER BY avg_temp_c DESC;


-- ── Query 4: Average stats per city (all runs) ───────────────────
-- Useful after multiple hourly runs accumulate
SELECT
    city_name,
    COUNT(*)                        AS total_readings,
    ROUND(AVG(temp_celsius), 2)     AS avg_temp_c,
    ROUND(MIN(temp_celsius), 2)     AS min_temp_c,
    ROUND(MAX(temp_celsius), 2)     AS max_temp_c,
    ROUND(AVG(humidity_pct), 1)     AS avg_humidity,
    ROUND(AVG(wind_speed_mps), 2)   AS avg_wind_mps
FROM weather_readings
GROUP BY city_name
ORDER BY avg_temp_c DESC;


-- ── Query 5: Most humid city ──────────────────────────────────────
SELECT
    city_name,
    humidity_pct,
    temp_celsius,
    weather_description,
    fetched_at_utc
FROM weather_readings
ORDER BY humidity_pct DESC, fetched_at_utc DESC
LIMIT 5;


-- ── Query 6: Wind speed ranking ───────────────────────────────────
SELECT
    city_name,
    ROUND(wind_speed_mps, 2)    AS wind_speed_mps,
    wind_deg                    AS wind_direction_deg,
    weather_main
FROM weather_readings
GROUP BY city_name
HAVING fetched_at_utc = MAX(fetched_at_utc)
ORDER BY wind_speed_mps DESC;


-- ── Query 7: Total records loaded ─────────────────────────────────
-- Quick data quality / row count check
SELECT
    COUNT(*)                        AS total_rows,
    COUNT(DISTINCT city_name)       AS unique_cities,
    MIN(fetched_at_utc)             AS first_fetch,
    MAX(fetched_at_utc)             AS latest_fetch
FROM weather_readings;
