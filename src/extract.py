"""
extract.py — Pulls live weather data from OpenWeatherMap API.

Responsibilities:
  - Hit the API for each city
  - Handle HTTP errors and timeouts gracefully
  - Return raw JSON as-is (no transformation here)
"""

import logging
import requests
from datetime import datetime
from typing import Optional, List
from config import OPENWEATHER_API_KEY, OPENWEATHER_BASE_URL, API_TIMEOUT_SECONDS, TEMP_UNIT

log = logging.getLogger(__name__)


def fetch_city_weather(city: str) -> Optional[dict]:
    """
    Fetch current weather for a single city.
    Returns the raw API response dict, or None on failure.
    """
    params = {
        "q":     city,
        "appid": OPENWEATHER_API_KEY,
        "units": TEMP_UNIT           # 'metric' gives Celsius
    }

    try:
        response = requests.get(
            OPENWEATHER_BASE_URL,
            params=params,
            timeout=API_TIMEOUT_SECONDS
        )
        response.raise_for_status()   # raises HTTPError for 4xx/5xx
        data = response.json()

        # Attach fetch timestamp so we know exactly when we pulled it
        data["_fetched_at"] = datetime.utcnow().isoformat()
        log.info(f"Fetched weather for {city} — temp: {data['main']['temp']}°C")
        return data

    except requests.exceptions.HTTPError as e:
        # e.g. 401 invalid API key, 404 city not found
        log.error(f"HTTP error for city '{city}': {e.response.status_code} {e.response.text}")
    except requests.exceptions.Timeout:
        log.error(f"Request timed out for city '{city}' after {API_TIMEOUT_SECONDS}s")
    except requests.exceptions.ConnectionError:
        log.error(f"Network connection error while fetching '{city}'")
    except Exception as e:
        log.error(f"Unexpected error fetching '{city}': {e}")

    return None


def extract_weather_data(cities: List[str]) -> List[dict]:
    """
    Fetch weather data for all cities.
    Returns a list of raw API response dicts (failed cities are skipped).
    """
    results = []
    for city in cities:
        data = fetch_city_weather(city)
        if data:
            results.append(data)

    log.info(f"Extraction complete: {len(results)}/{len(cities)} cities succeeded.")
    return results
