import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "..", "weather_db.sqlite")
con = sqlite3.connect(db_path)
cur = con.cursor()

SEP = "=" * 62

queries = [
    ("Q1 — Latest reading per city (hottest to coldest)",
     """SELECT city_name, temp_celsius, feels_like_celsius, humidity_pct,
               weather_description, heat_category
        FROM weather_readings
        WHERE fetched_at_utc = (
            SELECT MAX(fetched_at_utc) FROM weather_readings w2
            WHERE w2.city_name = weather_readings.city_name)
        ORDER BY temp_celsius DESC"""),

    ("Q2 — Heat category distribution",
     """SELECT heat_category, COUNT(DISTINCT city_name) AS city_count,
               GROUP_CONCAT(city_name) AS cities,
               ROUND(AVG(temp_celsius),1) AS avg_temp_c
        FROM weather_readings
        GROUP BY heat_category
        ORDER BY avg_temp_c DESC"""),

    ("Q3 — Average stats per city (all pipeline runs)",
     """SELECT city_name, COUNT(*) AS readings,
               ROUND(AVG(temp_celsius),2) AS avg_temp_c,
               ROUND(MIN(temp_celsius),2) AS min_temp_c,
               ROUND(MAX(temp_celsius),2) AS max_temp_c,
               ROUND(AVG(humidity_pct),1) AS avg_humidity_pct
        FROM weather_readings
        GROUP BY city_name
        ORDER BY avg_temp_c DESC"""),

    ("Q4 — Most humid cities",
     """SELECT city_name, humidity_pct, temp_celsius, weather_description
        FROM weather_readings
        ORDER BY humidity_pct DESC
        LIMIT 5"""),

    ("Q5 — Total records in database",
     """SELECT COUNT(*) AS total_rows,
               COUNT(DISTINCT city_name) AS unique_cities,
               MIN(fetched_at_utc) AS first_fetch,
               MAX(fetched_at_utc) AS latest_fetch
        FROM weather_readings"""),
]

for title, sql in queries:
    print("\n" + SEP)
    print("  " + title)
    print(SEP)
    cur.execute(sql)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    col_fmt = "  ".join("{:<24}".format(c) for c in cols)
    print("  " + col_fmt)
    print("  " + "-" * (26 * len(cols)))
    for row in rows:
        row_fmt = "  ".join("{:<24}".format(str(v) if v is not None else "NULL") for v in row)
        print("  " + row_fmt)

con.close()
print("\n" + SEP)
print("  All queries complete!")
print(SEP)
