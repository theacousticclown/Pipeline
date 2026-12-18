-- Replace YOUR_GCP_PROJECT with your Google Cloud project ID.
SELECT
  DATE(hourly_timestamp) AS forecast_date,
  COUNT(*) AS hourly_records,
  ROUND(AVG(temperature_celsius), 2) AS average_temperature_c,
  ROUND(MAX(temperature_celsius), 2) AS peak_temperature_c,
  ROUND(AVG(relative_humidity_percentage), 2) AS average_humidity_pct,
  ROUND(MAX(heat_stress_index), 2) AS peak_screening_index
FROM
  `YOUR_GCP_PROJECT.marketing_tech_pipeline.weather_metrics_hourly`
GROUP BY forecast_date
ORDER BY forecast_date DESC
LIMIT 7;
