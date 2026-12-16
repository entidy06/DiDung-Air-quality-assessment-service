"""Publish forecast-time feature engineering and separate retrospective EDA tables."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from download_data import write_json
from hcm_old_feature_calculations import (
    FEATURE_QUALITY, FORECAST_FEATURES, KEY, RAIN_PEAK, RAIN_SUM, RAIN_TIDE_STATION,
    derive_forecast_features, derive_historical_daily,
)
from hcm_old_forcing import tide_forcing, zone_key
from hcm_old_weather_inputs import read_historical_hourly, weather_centres
from preprocess_data import DATA, DAYS, LOCAL_TZ, read_records

INTERIM, PROCESSED = DATA / "interim", DATA / "processed"
ZONE_PATH = PROCESSED / "unsupervised_zone_daily.parquet"
CELL_PATH = PROCESSED / "unsupervised_cell_daily.parquet"
TIDE_FEATURE = f"tide_{RAIN_TIDE_STATION}_peak_m"
TIDE_PEAK_TIME = f"tide_{RAIN_TIDE_STATION}_peak_at_local"
READINESS = ["engineered_rain_ready", "engineered_rain_tide_ready"]
MODEL_INPUTS = {
    "rain_baseline_phu_an": [RAIN_SUM, TIDE_FEATURE],
    "add_rain_3h": [RAIN_SUM, TIDE_FEATURE, "forecast_rain_max_3h_mm"],
    "add_antecedent_rain": [RAIN_SUM, TIDE_FEATURE, "antecedent_rain_72h_mm"],
    "engineered_rain": [RAIN_SUM, "forecast_rain_max_3h_mm", "antecedent_rain_72h_mm"],
    "engineered_rain_tide": [RAIN_SUM, "forecast_rain_max_3h_mm", "antecedent_rain_72h_mm",
                             TIDE_FEATURE],
}
OPTIONAL_INPUTS = [
    RAIN_PEAK, "forecast_wet_hours_24h", "forecast_soil_moisture_0_7cm",
    "forecast_runoff_sum_mm", "forecast_rain_near_tide_peak_mm", "tide_nha_be_peak_m",
]


def check_decision_times(hourly, tide):
    if hourly.duplicated([*KEY, "valid_at_utc"]).any():
        raise ValueError("Duplicate forecast hourly key")
    if (hourly.valid_at_utc.lt(hourly.decision_at_utc).any()
            or hourly.valid_at_utc.gt(hourly.decision_at_utc + pd.Timedelta(days=1)).any()):
        raise ValueError("Forecast hour lies outside its local day")
    if hourly.assumed_available_at_utc.gt(hourly.decision_at_utc).any():
        raise ValueError("Forecast becomes available after its local midnight decision")
    midnight = tide.local_date.dt.tz_localize(LOCAL_TZ)
    if tide.issued_at_local.gt(midnight).any():
        raise ValueError("Tide forecast was published after its local midnight decision")
    peak = tide.tide_forecast_peak_at_local
    if (peak.lt(midnight).any() or peak.gt(midnight + pd.Timedelta(days=1)).any()):
        raise ValueError("Tide peak lies outside the local forecast day")


def merge_zone_features(base, features):
    joined = base[KEY + [RAIN_SUM, RAIN_PEAK]].merge(
        features[KEY + [RAIN_SUM, RAIN_PEAK]], on=KEY, validate="one_to_one", suffixes=("", "_new")
    )
    if len(joined) != len(base) or any(
        not np.allclose(joined[name], joined[f"{name}_new"], equal_nan=True)
        for name in (RAIN_SUM, RAIN_PEAK)
    ):
        raise ValueError("Archive does not reproduce the existing rain features")
    additions = [*FORECAST_FEATURES, *FEATURE_QUALITY]
    zones = base.drop(columns=additions + READINESS, errors="ignore").merge(
        features[KEY + additions], on=KEY, validate="one_to_one"
    )
    zones["engineered_rain_ready"] = zones[MODEL_INPUTS["engineered_rain"]].notna().all(axis=1)
    zones["engineered_rain_tide_ready"] = zones[MODEL_INPUTS["engineered_rain_tide"]].notna().all(axis=1)
    return zones


def write_cell_features(source, target, zones):
    """Attach one feature row per zone/day to all of its cells in bounded batches."""
    additions = [*FORECAST_FEATURES, *FEATURE_QUALITY, *READINESS]
    lookup = zones[KEY + additions]
    parquet = pq.ParquetFile(source)
    columns = [name for name in parquet.schema_arrow.names if name not in additions
               and name not in {"ready_for_engineered_rain_ranking", "ready_for_engineered_rain_tide_ranking"}]
    schema = cell_arrow_schema(parquet.schema_arrow, columns)
    total = rain_ready = tide_ready = 0
    with pq.ParquetWriter(target, schema, compression="zstd") as writer:
        for batch in parquet.iter_batches(columns=columns, batch_size=100_000):
            frame = batch.to_pandas().merge(lookup, on=KEY, how="left", validate="many_to_one")
            if frame[READINESS].isna().any().any():
                raise ValueError("Cell-day row has no weather zone/date feature match")
            usable_terrain = frame.terrain_ready & frame.land_candidate
            frame["ready_for_engineered_rain_ranking"] = usable_terrain & frame.engineered_rain_ready
            frame["ready_for_engineered_rain_tide_ranking"] = usable_terrain & frame.engineered_rain_tide_ready
            table = pa.Table.from_pandas(frame, schema=schema, preserve_index=False)
            writer.write_table(table)
            total += len(frame)
            rain_ready += int(frame.ready_for_engineered_rain_ranking.sum())
            tide_ready += int(frame.ready_for_engineered_rain_tide_ranking.sum())
    if total != parquet.metadata.num_rows:
        raise ValueError("The number of cell-day rows changed during feature engineering")
    return {"rows": total, "ready_for_rain_ranking": rain_ready, "ready_for_rain_tide_ranking": tide_ready}


def cell_arrow_schema(previous, columns):
    additions = [pa.field(name, pa.float64()) for name in [*FORECAST_FEATURES, *FEATURE_QUALITY]]
    flags = [pa.field(name, pa.bool_()) for name in (
        *READINESS, "ready_for_engineered_rain_ranking", "ready_for_engineered_rain_tide_ranking"
    )]
    return pa.schema([*(previous.field(name) for name in columns), *additions, *flags])


def main():
    base = pd.read_parquet(ZONE_PATH)
    centres = weather_centres()
    if (set(base.weather_zone_id) != {zone_key(lat, lon) for lat, lon in centres}
            or len(base) != len(centres) * len(DAYS) or base.duplicated(KEY).any()):
        raise ValueError("Expected the complete pre-merger HCMC zone-day key panel")
    original_audit = json.loads((PROCESSED / "preprocess_summary.json").read_text(encoding="utf-8"))
    delay = original_audit["assumed_rain_publication_lag_h"]
    tide_issues = []
    tide = tide_forcing(tide_issues)
    forecast_hourly, daily = derive_forecast_features(base, tide, centres, delay)
    check_decision_times(forecast_hourly, tide)
    zones = merge_zone_features(base, daily)
    phu_an = tide.loc[tide.station_id.eq(RAIN_TIDE_STATION),
                     ["local_date", "tide_forecast_peak_m", "tide_forecast_peak_at_local"]]
    zones = zones.drop(columns=TIDE_PEAK_TIME, errors="ignore").merge(
        phu_an.rename(columns={"tide_forecast_peak_at_local": TIDE_PEAK_TIME}),
        on="local_date", validate="many_to_one",
    )
    if not np.allclose(zones[TIDE_FEATURE], zones.pop("tide_forecast_peak_m"), equal_nan=True):
        raise ValueError("Tide forecasts changed since the base tables were built")
    historical_hourly = read_historical_hourly(centres)
    historical = derive_historical_daily(historical_hourly, centres)
    historical = historical.merge(zones[KEY + [RAIN_SUM]], on=KEY, validate="one_to_one")
    if "historical_rain_sum_mm" in historical:
        historical["forecast_minus_era5_rain_sum_mm"] = historical[RAIN_SUM] - historical["historical_rain_sum_mm"]

    audit = {
        "scope": "pre-merger HCMC, Asia/Ho_Chi_Minh, local midnight forecast",
        "local_days": len(DAYS),
        "weather_zones": len(centres),
        "zone_days": len(zones),
        "assumed_publication_lag_hours": delay,
        "feature_complete_zone_days": zones[[RAIN_SUM, RAIN_PEAK, *FORECAST_FEATURES, TIDE_FEATURE]].count().to_dict(),
        "input_sets": MODEL_INPUTS,
        "input_set_complete_zone_days": {
            name: int(zones[fields].notna().all(axis=1).sum()) for name, fields in MODEL_INPUTS.items()
        },
        "intersection_complete_zone_days": int(zones[
            sorted({field for fields in MODEL_INPUTS.values() for field in fields})
        ].notna().all(axis=1).sum()),
        "experimental_features": OPTIONAL_INPUTS,
        "local_days_without_phu_an_peak_time": phu_an.loc[
            phu_an.tide_forecast_peak_at_local.isna(), "local_date"
        ].dt.strftime("%Y-%m-%d").tolist(),
        "soil_moisture_all_zero_zones": [
            zone for zone, values in zones.groupby("weather_zone_id").forecast_soil_moisture_0_7cm
            if values.eq(0).all()
        ],
        "history_grids_by_dataset": historical_hourly.groupby("dataset").source_grid_id.nunique().to_dict(),
        "historical_complete_zone_days": {
            name: int(historical[name].count()) for name in historical
            if name.startswith("historical_") and not name.endswith("_hours")
        },
        "forecast_hourly_rows_with_padding": len(forecast_hourly),
        "historical_hourly_rows": len(historical_hourly),
        "input_issues": {
            "forecast_feature_runs": [
                {"local_date": row["local_date"], "detail": row.get("detail", row.get("extra_fields_error"))}
                for row in read_records("weather_hcm_old_feature_runs")
                if row["status"] != "downloaded" or "extra_fields_error" in row
            ],
            "historical": [
                {"dataset": row["dataset"], "detail": row["detail"]}
                for row in read_records("weather_hcm_old_histories") if row["status"] != "downloaded"
            ],
            "tide": tide_issues,
        },
    }
    with TemporaryDirectory(dir=DATA, prefix=".weather-features-") as directory:
        staged = Path(directory)
        audit["cell_days"] = write_cell_features(CELL_PATH, staged / CELL_PATH.name, zones)
        outputs = {
            INTERIM / "weather_feature_forecasts_hourly.parquet": forecast_hourly,
            INTERIM / "weather_historical_hourly.parquet": historical_hourly,
            INTERIM / "tide_daily.parquet": tide,
            PROCESSED / "weather_historical_daily.parquet": historical,
            ZONE_PATH: zones,
        }
        for path, table in outputs.items():
            table.to_parquet(staged / path.name, index=False, compression="zstd")
        audit_path = PROCESSED / "weather_feature_engineering_summary.json"
        write_json(staged / audit_path.name, audit)
        for path in [*outputs, CELL_PATH, audit_path]:
            (staged / path.name).replace(path)
    print(f"{len(zones):,} zone-days, {audit['cell_days']['rows']:,} cell-days")
    print(f"Forecast fields: {audit['feature_complete_zone_days']}")
    print(f"Historical weather: {audit['history_grids_by_dataset']}")
    print(audit_path)


if __name__ == "__main__":
    main()
