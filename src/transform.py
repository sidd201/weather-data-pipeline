"""
transform.py — Cleans, flattens, and enriches raw weather JSON.

Responsibilities:
  - Flatten nested JSON fields into a flat row structure
  - Standardise data types
  - Add derived/calculated columns
  - Handle missing fields defensively
"""

import logging
import pandas as pd
from datetime import datetime, timezone
from typing import Optional, List

log = logging.getLogger(__name__)


def flatten_weather_record(record: dict) -> Optional[dict]:
    """
    Convert one raw OpenWeatherMap API response into a flat dictionary.

    OpenWeatherMap nests data like:
      record["main"]["temp"], record["wind"]["speed"], etc.
    We pull everything into a single-level dict for easy DataFrame creation.
    """
    try:
        flat = {
            # ── Identity ─────────────────────────────────────────────────────
            "city_name":        record.get("name", "UNKNOWN"),
            "country_code":     record.get("sys", {}).get("country", ""),
            "city_id":          record.get("id"),

            # ── Temperature (Celsius when units=metric) ───────────────────────
            "temp_celsius":     record["main"]["temp"],
            "feels_like_celsius": record["main"]["feels_like"],
            "temp_min_celsius": record["main"]["temp_min"],
            "temp_max_celsius": record["main"]["temp_max"],

            # ── Atmospheric ───────────────────────────────────────────────────
            "humidity_pct":     record["main"]["humidity"],
            "pressure_hpa":     record["main"]["pressure"],
            "visibility_m":     record.get("visibility", None),

            # ── Wind ──────────────────────────────────────────────────────────
            "wind_speed_mps":   record.get("wind", {}).get("speed", None),
            "wind_deg":         record.get("wind", {}).get("deg", None),

            # ── Sky ───────────────────────────────────────────────────────────
            "cloudiness_pct":   record.get("clouds", {}).get("all", None),
            "weather_main":     record["weather"][0]["main"] if record.get("weather") else None,
            "weather_description": record["weather"][0]["description"] if record.get("weather") else None,

            # ── Rain / Snow (optional fields) ──────────────────────────────────
            "rain_1h_mm":       record.get("rain", {}).get("1h", 0.0),
            "snow_1h_mm":       record.get("snow", {}).get("1h", 0.0),

            # ── Timestamps ───────────────────────────────────────────────────
            "sunrise_utc":      pd.to_datetime(record["sys"]["sunrise"], unit="s", utc=True),
            "sunset_utc":       pd.to_datetime(record["sys"]["sunset"],  unit="s", utc=True),
            "api_timestamp_utc": pd.to_datetime(record["dt"],           unit="s", utc=True),
            "fetched_at_utc":   pd.to_datetime(record.get("_fetched_at")),
        }
        return flat

    except KeyError as e:
        log.error(f"Missing expected field in record for city '{record.get('name')}': {e}")
        return None


def add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Add calculated columns that add analytical value."""

    # Heat index category (simple bucketing — easy to explain in interview)
    def heat_category(temp):
        if temp < 15:   return "Cold"
        elif temp < 25: return "Comfortable"
        elif temp < 35: return "Warm"
        else:           return "Hot"

    df["heat_category"] = df["temp_celsius"].apply(heat_category)

    # Daylight duration in hours
    df["daylight_hours"] = (
        (df["sunset_utc"] - df["sunrise_utc"])
        .dt.total_seconds() / 3600
    ).round(2)

    # Time partitions for easy SQL GROUP BY
    df["record_date"]  = df["fetched_at_utc"].dt.date
    df["record_hour"]  = df["fetched_at_utc"].dt.hour
    df["record_month"] = df["fetched_at_utc"].dt.to_period("M").astype(str)

    # Feels-like delta (comfort perception vs actual temp)
    df["feels_like_delta"] = (df["feels_like_celsius"] - df["temp_celsius"]).round(2)

    return df


def transform_weather_data(raw_records: List[dict]) -> pd.DataFrame:
    """
    Full transformation pipeline.
    Returns a clean, analysis-ready DataFrame.
    """
    log.info(f"Transforming {len(raw_records)} raw records...")

    # 1. Flatten each record
    flat_records = [flatten_weather_record(r) for r in raw_records]
    flat_records = [r for r in flat_records if r is not None]   # drop failed

    if not flat_records:
        log.error("No records survived flattening.")
        return pd.DataFrame()

    df = pd.DataFrame(flat_records)
    log.info(f"Flattened into DataFrame: {df.shape[0]} rows × {df.shape[1]} columns")

    # 2. Type enforcement
    df["humidity_pct"]   = df["humidity_pct"].astype(int)
    df["pressure_hpa"]   = df["pressure_hpa"].astype(float)
    df["temp_celsius"]   = df["temp_celsius"].astype(float).round(2)
    df["city_name"]      = df["city_name"].str.strip().str.title()
    df["weather_description"] = df["weather_description"].str.strip().str.lower()

    # 3. Fill optional numeric nulls with 0 (no rain/snow = 0, not NULL)
    df["rain_1h_mm"] = df["rain_1h_mm"].fillna(0.0)
    df["snow_1h_mm"] = df["snow_1h_mm"].fillna(0.0)

    # 4. Add derived columns
    df = add_derived_columns(df)

    log.info(f"Transformation complete. Final shape: {df.shape}")
    return df
