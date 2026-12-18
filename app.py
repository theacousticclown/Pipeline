"""Streamlit interface for the Open-Meteo data pipeline."""
from __future__ import annotations

import logging
import os

import pandas as pd
import streamlit as st

from pipeline import DEFAULT_LATITUDE, DEFAULT_LONGITUDE, run_pipeline, load_to_bigquery

logging.basicConfig(level=logging.INFO)
st.set_page_config(page_title="Weather Data Pipeline", page_icon="🌦️", layout="wide")

st.title("🌦️ Weather Data Pipeline")
st.caption(
    "Fetch hourly weather data from Open-Meteo, transform it, inspect the results, "
    "and optionally load it into BigQuery."
)

with st.sidebar:
    st.header("Pipeline settings")
    latitude = st.number_input("Latitude", min_value=-90.0, max_value=90.0, value=DEFAULT_LATITUDE)
    longitude = st.number_input("Longitude", min_value=-180.0, max_value=180.0, value=DEFAULT_LONGITUDE)
    forecast_days = st.slider("Forecast days", min_value=1, max_value=7, value=1)
    run_button = st.button("Fetch and transform", type="primary", use_container_width=True)

if run_button:
    with st.spinner("Fetching and transforming weather data..."):
        try:
            st.session_state["weather_df"] = run_pipeline(latitude, longitude, forecast_days)
            st.session_state["location"] = (latitude, longitude)
            st.success(f"Successfully processed {len(st.session_state['weather_df']):,} hourly records.")
        except Exception as exc:
            st.error(f"Pipeline failed: {exc}")
            logging.exception("Streamlit pipeline execution failed")

df = st.session_state.get("weather_df")
if isinstance(df, pd.DataFrame) and not df.empty:
    st.subheader("Latest pipeline output")
    a, b, c = st.columns(3)
    a.metric("Records", f"{len(df):,}")
    b.metric("Average temperature", f"{df['temperature_celsius'].mean():.1f} °C")
    c.metric("Average humidity", f"{df['relative_humidity_percentage'].mean():.1f} %")

    chart_df = df.set_index("hourly_timestamp")[["temperature_celsius", "relative_humidity_percentage"]]
    st.line_chart(chart_df)
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.download_button(
        "Download transformed data (CSV)",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="weather_metrics_hourly.csv",
        mime="text/csv",
    )

    st.divider()
    st.subheader("Optional: Load into BigQuery")
    project_id = st.text_input(
        "Google Cloud project ID",
        value=os.getenv("GCP_PROJECT_ID", ""),
        help="The service account or Application Default Credentials must have BigQuery write access.",
    )
    dataset_id = st.text_input("Dataset", value=os.getenv("BQ_DATASET", "marketing_tech_pipeline"))
    table_id = st.text_input("Table", value=os.getenv("BQ_TABLE", "weather_metrics_hourly"))

    if st.button("Load displayed data into BigQuery"):
        if not project_id.strip():
            st.warning("Enter a Google Cloud project ID first.")
        else:
            try:
                with st.spinner("Loading records into BigQuery..."):
                    count = load_to_bigquery(df, project_id.strip(), dataset_id.strip(), table_id.strip())
                st.success(f"Loaded {count:,} rows into {project_id}.{dataset_id}.{table_id}.")
            except Exception as exc:
                st.error(f"BigQuery load failed: {exc}")
                logging.exception("BigQuery load failed")
else:
    st.info("Choose the location and forecast period, then click **Fetch and transform**.")
    st.markdown(
        "**How it works:** Open-Meteo API → validation and transformation → "
        "interactive preview / CSV export → optional BigQuery load."
    )
