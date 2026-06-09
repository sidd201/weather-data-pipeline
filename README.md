# Weather Data Pipeline

A production-style ETL data pipeline that ingests real-time weather data from the OpenWeatherMap API, processes it through a two-layer architecture (S3 data lake + MySQL warehouse), and runs analytical SQL queries for trend analysis and anomaly detection.

Built as a demonstration of data engineering fundamentals: API ingestion, data transformation, validation, cloud storage, and automated scheduling.

---

## Architecture

```
OpenWeatherMap API
        │
        ▼
  [ EXTRACT ]  ──── fetch JSON for 5 Indian cities
        │
        ▼
  [ VALIDATE ] ──── check required fields, ranges, types
        │
        ▼
  [ TRANSFORM ] ─── flatten nested JSON, type casting,
        │            derived columns, null handling
        │
        ├────────────────────────────────────────┐
        ▼                                        ▼
  [ LOAD → MySQL ]                       [ LOAD → AWS S3 ]
  Cleaned rows for querying              Raw JSON (data lake)
  (warehouse layer)                      (replay / audit layer)
        │
        ▼
  [ SQL Analytics ]
  11 queries: trends, rankings,
  anomaly detection, pipeline health
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11 |
| Data manipulation | pandas 2.2 |
| API client | requests |
| Database ORM | SQLAlchemy + mysql-connector |
| Data warehouse | MySQL 8 |
| Cloud storage | AWS S3 (boto3) |
| Scheduling | schedule library |
| Config / secrets | python-dotenv |
| Version control | Git + GitHub |

---

## Project Structure

```
weather-pipeline/
│
├── src/
│   ├── main.py        ← orchestrator: runs full ETL cycle hourly
│   ├── config.py      ← all settings loaded from environment variables
│   ├── extract.py     ← API calls + error handling
│   ├── transform.py   ← flatten JSON, type casting, derived columns
│   ├── validate.py    ← data quality checks (raw + transformed)
│   └── load.py        ← writes to MySQL + S3
│
├── sql/
│   └── queries.sql    ← 11 analytical queries
│
├── data/
│   └── sample_output.csv  ← example of transformed data
│
├── docs/
│   └── architecture.png   ← pipeline diagram
│
├── .env.example       ← template for environment variables
├── .gitignore
└── requirements.txt
```

---

## Setup & Run

### 1. Clone and install
```bash
git clone https://github.com/yourusername/weather-pipeline.git
cd weather-pipeline
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
# Edit .env with your API key, MySQL password, and AWS credentials
```

### 3. Set up MySQL database
```bash
mysql -u root -p
CREATE DATABASE weather_db;
EXIT;
```
The pipeline creates the `weather_readings` table automatically on first run.

### 4. Get your free OpenWeatherMap API key
1. Go to [openweathermap.org/api](https://openweathermap.org/api)
2. Sign up (free) → My API Keys → copy your key
3. Paste it in `.env`

### 5. Run the pipeline
```bash
cd src
python main.py
```
The pipeline runs once immediately, then every hour automatically.

---

## Sample SQL Output

**Query 1 — Latest city temperatures:**
| city_name | temp_celsius | humidity_pct | weather_description | heat_category |
|-----------|-------------|-------------|---------------------|---------------|
| Delhi | 41.2 | 22 | clear sky | Hot |
| Mumbai | 33.5 | 78 | light rain | Warm |
| Pune | 31.0 | 55 | few clouds | Warm |
| Hyderabad | 38.7 | 30 | haze | Hot |
| Bangalore | 27.3 | 65 | overcast clouds | Comfortable |

---

## Key Concepts Demonstrated

- **Two-layer storage** — raw JSON in S3 (data lake) + structured data in MySQL (warehouse) mirrors production patterns
- **Data validation at two stages** — before and after transformation catches quality issues early
- **Derived columns** — `heat_category`, `daylight_hours`, `feels_like_delta` add analytical value beyond raw API data
- **Window functions** — rolling averages, anomaly detection (z-score), and ranking in SQL
- **Error handling** — every network call and DB operation wrapped in try/except with structured logging
- **Scheduling** — automated hourly runs without any external tools

---

## What I Would Add With More Time

- Apache Airflow DAG to replace the schedule library (industry standard orchestration)
- Dockerfile for containerised deployment
- Dashboard using Metabase or Grafana connected to MySQL
- Data partitioning in MySQL by `record_date` for query performance at scale
- Unit tests for transform and validate modules

---

## Author

**[Your Name]** · CSE Final Year · [LinkedIn](https://linkedin.com/in/yourprofile) · [GitHub](https://github.com/yourusername)
