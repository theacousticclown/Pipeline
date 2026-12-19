"""Open-Meteo ingestion pipeline with optional BigQuery persistence."""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict

import pandas as pd
import requests

LOGGER = logging.getLogger(__name__)
API_URL = "https://api.open-meteo.com/v1/forecast"
DEFAULT_LATITUDE = 13.0827
DEFAULT_LONGITUDE = 80.2707


def fetch_raw_data(
    latitude: float = DEFAULT_LATITUDE,
    longitude: float = DEFAULT_LONGITUDE,
    forecast_days: int = 1,
    timeout: int = 20,
) -> Dict[str, Any]:
    """Fetch hourly weather data from Open-Meteo."""
    if not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90.")
    if not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180.")
    if not 1 <= forecast_days <= 16:
        raise ValueError("forecast_days must be between 1 and 16.")

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "temperature_2m,relative_humidity_2m",
        "forecast_days": forecast_days,
        "timezone": "auto",
    }
    LOGGER.info("Fetching Open-Meteo data for %s, %s", latitude, longitude)
    try:
        response = requests.get(API_URL, params=params, timeout=timeout)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException:
        LOGGER.exception("Open-Meteo request failed")
        raise
    except ValueError:
        LOGGER.exception("Open-Meteo returned invalid JSON")
        raise

    if not isinstance(payload, dict) or not isinstance(payload.get("hourly"), dict):
        raise ValueError("Unexpected API response: missing 'hourly' object.")
    return payload


def transform_data(raw_data: Dict[str, Any]) -> pd.DataFrame:
    """Flatten, validate, clean, and enrich the API response."""
    hourly = raw_data.get("hourly") or {}
    required = ("time", "temperature_2m", "relative_humidity_2m")
    missing = [key for key in required if key not in hourly]
    if missing:
        raise ValueError("API response is missing: " + ", ".join(missing))

    lengths = {len(hourly[key]) for key in required}
    if len(lengths) != 1:
        raise ValueError("Hourly API arrays have inconsistent lengths.")

    df = pd.DataFrame(
        {
            "hourly_timestamp": pd.to_datetime(hourly["time"], errors="coerce", utc=True),
            "temperature_celsius": pd.to_numeric(hourly["temperature_2m"], errors="coerce"),
            "relative_humidity_percentage": pd.to_numeric(
                hourly["relative_humidity_2m"], errors="coerce"
            ),
        }
    )
    df = df.dropna(subset=["hourly_timestamp"]).copy()
    df["relative_humidity_percentage"] = df[
        "relative_humidity_percentage"
    ].clip(lower=0, upper=100)
    df["extracted_at"] = datetime.now(timezone.utc)
    # A simple screening metric for demonstration; not an official heat index.
    df["heat_stress_index"] = (
        df["temperature_celsius"] + 0.1 * df["relative_humidity_percentage"]
    )
    return df.reset_index(drop=True)


def load_to_bigquery(
    df: pd.DataFrame,
    project_id: str | None = None,
    dataset_id: str | None = None,
    table_id: str | None = None,
) -> int:
    """Append transformed rows to BigQuery. Uses Application Default Credentials."""
    if df.empty:
        LOGGER.warning("No rows to load.")
        return 0

    project_id = project_id or os.getenv("GCP_PROJECT_ID")
    dataset_id = dataset_id or os.getenv("BQ_DATASET", "marketing_tech_pipeline")
    table_id = table_id or os.getenv("BQ_TABLE", "weather_metrics_hourly")
    if not project_id:
        raise ValueError("Set GCP_PROJECT_ID to your Google Cloud project ID.")

    try:
        from google.cloud import bigquery
    except ImportError as exc:
        raise RuntimeError(
            "BigQuery support is not installed. Install google-cloud-bigquery."
        ) from exc

    client = bigquery.Client(project=project_id)
    table_ref = f"{project_id}.{dataset_id}.{table_id}"
    schema = [
        bigquery.SchemaField("hourly_timestamp", "TIMESTAMP"),
        bigquery.SchemaField("temperature_celsius", "FLOAT"),
        bigquery.SchemaField("relative_humidity_percentage", "FLOAT"),
        bigquery.SchemaField("extracted_at", "TIMESTAMP"),
        bigquery.SchemaField("heat_stress_index", "FLOAT"),
    ]
    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
    )
    job = client.load_table_from_dataframe(df, table_ref, job_config=job_config)
    job.result()
    LOGGER.info("Loaded %d rows into %s", job.output_rows or len(df), table_ref)
    return int(job.output_rows or len(df))


def run_pipeline(
    latitude: float = DEFAULT_LATITUDE,
    longitude: float = DEFAULT_LONGITUDE,
    forecast_days: int = 1,
) -> pd.DataFrame:
    """Fetch and transform records, without requiring BigQuery credentials."""
    return transform_data(fetch_raw_data(latitude, longitude, forecast_days))
