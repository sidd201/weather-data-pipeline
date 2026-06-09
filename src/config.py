"""
config.py — Central configuration for the Weather Data Pipeline.
All secrets are loaded from environment variables (never hardcoded).
"""

import os
from dotenv import load_dotenv

load_dotenv()   # reads .env file in project root

# ── API settings ─────────────────────────────────────────────────────────────
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5/weather"
API_TIMEOUT_SECONDS = 10

# Cities to track (Indian cities — easy to discuss in interview)
CITIES = [
    "Mumbai",
    "Pune",
    "Delhi",
    "Bangalore",
    "Hyderabad"
]

# ── MySQL settings ────────────────────────────────────────────────────────────
DB_HOST     = os.getenv("DB_HOST", "localhost")
DB_PORT     = int(os.getenv("DB_PORT", 3306))
DB_NAME     = os.getenv("DB_NAME", "weather_db")
DB_USER     = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# ── AWS S3 settings ───────────────────────────────────────────────────────────
AWS_ACCESS_KEY     = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_KEY     = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION         = os.getenv("AWS_REGION", "ap-south-1")   # Mumbai region
S3_BUCKET_NAME     = os.getenv("S3_BUCKET_NAME", "weather-pipeline-raw")
S3_PREFIX          = "raw/weather"

# ── Pipeline settings ─────────────────────────────────────────────────────────
PIPELINE_LOG_FILE  = "logs/pipeline.log"

# Temperature unit: metric = Celsius, imperial = Fahrenheit
TEMP_UNIT = "metric"
