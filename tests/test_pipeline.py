import pandas as pd
import pytest

from pipeline import transform_data


def test_transform_flattens_and_derives_fields():
    raw = {
        "hourly": {
            "time": ["2026-12-19T00:00", "2026-12-19T01:00"],
            "temperature_2m": [25, 26],
            "relative_humidity_2m": [60, 70],
        }
    }
    result = transform_data(raw)
    assert len(result) == 2
    assert result.loc[0, "temperature_celsius"] == 25
    assert result.loc[0, "relative_humidity_percentage"] == 60
    assert result.loc[0, "heat_stress_index"] == pytest.approx(31)
    assert str(result["hourly_timestamp"].dt.tz) == "UTC"


def test_transform_rejects_mismatched_arrays():
    raw = {
        "hourly": {
            "time": ["2026-12-19T00:00"],
            "temperature_2m": [25, 26],
            "relative_humidity_2m": [60],
        }
    }
    with pytest.raises(ValueError, match="inconsistent lengths"):
        transform_data(raw)


def test_transform_handles_null_numeric_values():
    raw = {
        "hourly": {
            "time": ["2026-12-19T00:00"],
            "temperature_2m": [None],
            "relative_humidity_2m": ["bad"],
        }
    }
    result = transform_data(raw)
    assert pd.isna(result.loc[0, "temperature_celsius"])
    assert pd.isna(result.loc[0, "relative_humidity_percentage"])
