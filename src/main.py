"""
Weather Data Pipeline - Main Orchestrator
Runs the full ETL cycle: Extract → Validate → Transform → Load
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))  # ensure src/ is on path

import logging
import schedule
import time
from datetime import datetime

from extract import extract_weather_data
from transform import transform_weather_data
from load import load_to_mysql, load_raw_to_s3
from validate import validate_raw_data, validate_transformed_data
from config import CITIES, PIPELINE_LOG_FILE

# ── Logging setup ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(PIPELINE_LOG_FILE),
        logging.StreamHandler()          # also print to console
    ]
)
log = logging.getLogger(__name__)


def run_pipeline():
    """Execute one full ETL cycle for all configured cities."""
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    log.info(f"=== Pipeline run started | run_id={run_id} ===")

    # 1. EXTRACT
    log.info("Step 1/4 — Extracting weather data from API...")
    raw_data = extract_weather_data(CITIES)
    if not raw_data:
        log.error("Extraction returned no data. Aborting run.")
        return

    # 2. VALIDATE raw
    log.info("Step 2/4 — Validating raw data...")
    is_valid, issues = validate_raw_data(raw_data)
    if not is_valid:
        log.warning(f"Raw data validation issues found: {issues}")
        # We log but don't abort — partial data is still useful

    # 3. TRANSFORM
    log.info("Step 3/4 — Transforming data...")
    df = transform_weather_data(raw_data)
    if df.empty:
        log.error("Transform produced empty DataFrame. Aborting run.")
        return

    is_valid_t, issues_t = validate_transformed_data(df)
    if not is_valid_t:
        log.error(f"Transformed data failed validation: {issues_t}")
        return

    log.info(f"Transformed {len(df)} records successfully.")

    # 4. LOAD
    log.info("Step 4/4 — Loading data...")
    load_raw_to_s3(raw_data, run_id)      # raw JSON → S3 (data lake layer)
    load_to_mysql(df)                      # cleaned data → MySQL (warehouse layer)

    log.info(f"=== Pipeline run complete | run_id={run_id} ===\n")


if __name__ == "__main__":
    log.info("Weather pipeline starting. First run executing immediately...")
    run_pipeline()

    # Schedule to run every hour
    schedule.every(1).hours.do(run_pipeline)
    log.info("Scheduler active — pipeline runs every 1 hour. Press Ctrl+C to stop.")

    while True:
        schedule.run_pending()
        time.sleep(60)
