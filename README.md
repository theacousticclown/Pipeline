# Open-Meteo Data Pipeline

A small Python pipeline and Streamlit app that fetches hourly weather forecasts from the public Open-Meteo API, validates and transforms the response, displays the result, exports CSV, and optionally loads the data into Google BigQuery.

## Features

- Parameterised latitude, longitude, and forecast duration.
- Request timeout and clear API / response validation errors.
- Flattened hourly records with UTC timestamps and numeric cleaning.
- Derived `heat_stress_index` screening metric (temperature + 0.1 × relative humidity); this is an illustrative metric, not an official meteorological index.
- Streamlit table, chart, and CSV download.
- Optional BigQuery append using Google Application Default Credentials.

## Run locally

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The dashboard does not need BigQuery credentials for fetching, transforming, viewing, or downloading data.

## BigQuery setup

1. Create or select a Google Cloud project and enable the BigQuery API.
2. Configure Application Default Credentials locally, or configure a service account with permission to create/load tables.
3. Set `GCP_PROJECT_ID` to the project ID. Optionally set `BQ_DATASET` and `BQ_TABLE`.
4. In the dashboard, enter the project, dataset, and table, then click **Load displayed data into BigQuery**.

The loader expects the dataset to exist and appends rows to the table. Create the dataset first in the BigQuery console (the BigQuery Sandbox has limits; review current Google Cloud documentation before relying on dataset/table creation or streaming features). Repeated loads intentionally append forecast snapshots, so use `extracted_at` to distinguish refreshes and deduplicate downstream where appropriate.

## SQL summary

Edit `summary_query.sql` and replace `YOUR_GCP_PROJECT` with your project ID. Run it in the BigQuery SQL editor to inspect daily aggregates.

## Deploy to Streamlit Community Cloud

1. Push this repository to GitHub.
2. Open https://share.streamlit.io/ and sign in with GitHub.
3. Select this repository, branch `streamlit-fixes` (or merge it to `main` first), and set **Main file path** to `app.py`.
4. Deploy. No secrets are required for the public API / dashboard preview.
5. BigQuery loading requires credentials configured as Streamlit secrets. For production, use a dedicated service account and never commit its JSON key. Add the credential JSON to Streamlit Cloud **App settings → Secrets** and adapt authentication to use those secrets, or deploy in an environment with workload identity.

## Production considerations

- **Scheduling:** run the ingestion module on Cloud Scheduler + Cloud Run Jobs, or a managed orchestrator; keep the UI separate from scheduled ingestion.
- **Failure detection:** structured logs, non-zero job exit status, retry with exponential backoff for transient failures, and alerting on failed runs / stale data.
- **10× scale:** incremental time windows, batching, partitioned and clustered BigQuery tables, idempotent keys, retries, schema versioning, monitoring, and a queue/orchestrator if source volume grows.

## Repository layout

- `app.py` — Streamlit dashboard.
- `pipeline.py` — API fetch, transformation, and BigQuery load functions.
- `summary_query.sql` — BigQuery analytical query.
- `requirements.txt` — runtime dependencies.

## Notes

This repository implements **Task 2: Pipeline Building** from the assessment. The required storage target remains BigQuery; CSV is offered only as a convenient preview/export. Task 1 (Product Scoping) should be submitted as a separate clearly labelled section in the same repository if it is part of the overall assessment.
