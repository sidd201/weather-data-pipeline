"""
load.py — Writes data to two destinations:
  1. SQLite — cleaned, structured rows (local warehouse layer)
  2. AWS S3 — raw JSON files (data lake layer)

Two-layer architecture is a real production pattern.
Interviewers love when freshers can explain WHY both exist.
"""

import json
import logging
import boto3
import pandas as pd
from datetime import datetime
from typing import List
from sqlalchemy import create_engine, text
from botocore.exceptions import ClientError, NoCredentialsError

from config import (
    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD,
    AWS_ACCESS_KEY, AWS_SECRET_KEY, AWS_REGION,
    S3_BUCKET_NAME, S3_PREFIX
)

log = logging.getLogger(__name__)


# ── SQLite ─────────────────────────────────────────────────────────────────────

def get_db_engine():
    """Create and return a SQLAlchemy engine for SQLite (no server needed)."""
    import os
    # Store the DB file one level up from src/, in the project root
    db_path = os.path.join(os.path.dirname(__file__), "..", "weather_db.sqlite")
    db_path = os.path.abspath(db_path)
    connection_string = f"sqlite:///{db_path}"
    return create_engine(connection_string, connect_args={"check_same_thread": False})


def load_to_mysql(df: pd.DataFrame, table_name: str = "weather_readings") -> bool:
    """
    Load transformed DataFrame into SQLite.
    Uses 'append' mode — each run adds new rows (keeps history).
    """
    try:
        engine = get_db_engine()

        # Ensure table exists with correct schema (idempotent)
        create_table_if_not_exists(engine, table_name)

        # Write rows
        rows_before = get_row_count(engine, table_name)
        df.to_sql(
            name=table_name,
            con=engine,
            if_exists="append",
            index=False,
            chunksize=500             # write in batches for large datasets
        )
        rows_after = get_row_count(engine, table_name)
        inserted = rows_after - rows_before

        log.info(f"SQLite load complete: {inserted} new rows added to '{table_name}'.")
        return True

    except Exception as e:
        log.error(f"SQLite load failed: {e}")
        return False


def create_table_if_not_exists(engine, table_name: str):
    """Create the weather_readings table if it doesn't already exist (SQLite syntax)."""
    ddl = f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        id                    INTEGER         PRIMARY KEY AUTOINCREMENT,
        city_name             TEXT            NOT NULL,
        country_code          TEXT,
        city_id               INTEGER,
        temp_celsius          REAL,
        feels_like_celsius    REAL,
        temp_min_celsius      REAL,
        temp_max_celsius      REAL,
        humidity_pct          INTEGER,
        pressure_hpa          REAL,
        visibility_m          INTEGER,
        wind_speed_mps        REAL,
        wind_deg              INTEGER,
        cloudiness_pct        INTEGER,
        weather_main          TEXT,
        weather_description   TEXT,
        rain_1h_mm            REAL            DEFAULT 0.0,
        snow_1h_mm            REAL            DEFAULT 0.0,
        heat_category         TEXT,
        daylight_hours        REAL,
        feels_like_delta      REAL,
        record_date           TEXT,
        record_hour           INTEGER,
        record_month          TEXT,
        sunrise_utc           TEXT,
        sunset_utc            TEXT,
        api_timestamp_utc     TEXT,
        fetched_at_utc        TEXT            NOT NULL
    );
    """
    with engine.begin() as conn:
        conn.execute(text(ddl))


def get_row_count(engine, table_name: str) -> int:
    """Return current row count of a table."""
    with engine.begin() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
        return result.scalar()


# ── AWS S3 ─────────────────────────────────────────────────────────────────────

def get_s3_client():
    """Create and return a boto3 S3 client."""
    return boto3.client(
        "s3",
        region_name=AWS_REGION,
        aws_access_key_id=AWS_ACCESS_KEY,
        aws_secret_access_key=AWS_SECRET_KEY
    )


def load_raw_to_s3(raw_records: List[dict], run_id: str) -> bool:
    """
    Upload raw JSON records to S3 as a single file.
    Path pattern: s3://<bucket>/raw/weather/2024/06/09/run_20240609_143000.json

    Why store raw JSON? So we can always re-process from source truth
    if our transform logic changes — a core data engineering principle.
    """
    if not AWS_ACCESS_KEY or not S3_BUCKET_NAME:
        log.warning("AWS credentials not configured — skipping S3 upload.")
        return False

    try:
        client = get_s3_client()
        now = datetime.utcnow()

        # Date-partitioned path (like a real data lake)
        s3_key = (
            f"{S3_PREFIX}/"
            f"{now.year}/{now.month:02d}/{now.day:02d}/"
            f"run_{run_id}.json"
        )

        payload = json.dumps({
            "run_id":    run_id,
            "timestamp": now.isoformat(),
            "records":   raw_records
        }, indent=2, default=str)

        client.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=s3_key,
            Body=payload.encode("utf-8"),
            ContentType="application/json"
        )

        log.info(f"Raw JSON uploaded to s3://{S3_BUCKET_NAME}/{s3_key}")
        return True

    except NoCredentialsError:
        log.error("AWS credentials not found. Check your .env file.")
    except ClientError as e:
        log.error(f"S3 upload failed: {e.response['Error']['Message']}")
    except Exception as e:
        log.error(f"Unexpected S3 error: {e}")

    return False
