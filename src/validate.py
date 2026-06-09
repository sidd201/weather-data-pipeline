"""
validate.py — Data quality checks at two pipeline stages.

Stage 1: validate_raw_data    — checks raw API JSON before transformation
Stage 2: validate_transformed_data — checks DataFrame before loading to DB

This is what separates a professional pipeline from a student project.
"""

import logging
import pandas as pd
from typing import List, Tuple

log = logging.getLogger(__name__)

# Columns that must never be null in the final loaded data
REQUIRED_COLUMNS = [
    "city_name", "temp_celsius", "humidity_pct",
    "pressure_hpa", "weather_main", "fetched_at_utc"
]

# Acceptable ranges for sanity checks
VALID_RANGES = {
    "temp_celsius":   (-60, 60),
    "humidity_pct":   (0, 100),
    "pressure_hpa":   (870, 1085),
    "wind_speed_mps": (0, 120),
    "cloudiness_pct": (0, 100),
}


def validate_raw_data(raw_records: List[dict]) -> Tuple[bool, List[str]]:
    """
    Validate raw API JSON records before transformation.
    Returns (is_valid: bool, issues: list of issue messages)
    """
    issues = []

    if not raw_records:
        issues.append("Raw data is empty — no records to process.")
        return False, issues

    required_keys = ["main", "weather", "wind", "sys", "name", "dt"]

    for i, record in enumerate(raw_records):
        city = record.get("name", f"record_{i}")

        # Check required top-level keys exist
        for key in required_keys:
            if key not in record:
                issues.append(f"[{city}] Missing required key: '{key}'")

        # Check main sub-fields
        if "main" in record:
            for sub_key in ["temp", "humidity", "pressure"]:
                if sub_key not in record["main"]:
                    issues.append(f"[{city}] Missing 'main.{sub_key}'")

        # Check weather array is non-empty
        if "weather" in record and len(record["weather"]) == 0:
            issues.append(f"[{city}] 'weather' array is empty")

    is_valid = len(issues) == 0
    if is_valid:
        log.info(f"Raw validation passed for {len(raw_records)} records.")
    else:
        log.warning(f"Raw validation found {len(issues)} issue(s): {issues}")

    return is_valid, issues


def validate_transformed_data(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Validate the transformed DataFrame before loading to MySQL.
    Returns (is_valid: bool, issues: list of issue messages)
    """
    issues = []

    # 1. Not empty
    if df.empty:
        issues.append("DataFrame is empty after transformation.")
        return False, issues

    # 2. Required columns exist
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        issues.append(f"Missing required columns: {missing_cols}")

    # 3. Null check on required columns
    for col in REQUIRED_COLUMNS:
        if col in df.columns:
            null_count = df[col].isnull().sum()
            if null_count > 0:
                issues.append(f"Column '{col}' has {null_count} null value(s).")

    # 4. Duplicate city records in same batch
    dup_count = df.duplicated(subset=["city_name", "fetched_at_utc"]).sum()
    if dup_count > 0:
        issues.append(f"Found {dup_count} duplicate city+timestamp rows.")

    # 5. Range checks
    for col, (low, high) in VALID_RANGES.items():
        if col in df.columns:
            out_of_range = df[(df[col] < low) | (df[col] > high)]
            if not out_of_range.empty:
                issues.append(
                    f"Column '{col}' has {len(out_of_range)} out-of-range values "
                    f"(expected {low}–{high})."
                )

    is_valid = len(issues) == 0
    if is_valid:
        log.info(f"Transformed data validation passed. {len(df)} rows ready to load.")
    else:
        log.error(f"Transformed data validation FAILED with {len(issues)} issue(s): {issues}")

    return is_valid, issues
