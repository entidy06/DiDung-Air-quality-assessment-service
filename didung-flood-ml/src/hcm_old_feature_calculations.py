"""Calculate forecast-time and retrospective weather features on separate tables."""

from datetime import timedelta

import numpy as np
import pandas as pd

from download_hcm_old_weather_features import IFS_FIELDS, START_PADDING
from hcm_old_forcing import zone_key
from hcm_old_weather_inputs import locations_by_ifs_zone, read_hourly
from preprocess_data import DAYS, LOCAL_TZ, available_asset, read_records

KEY = ["weather_zone_id", "local_date"]
RAIN_SUM = "forecast_rain_sum_mm"
RAIN_PEAK = "forecast_rain_max_hour_mm"
FORECAST_FEATURES = [
    "forecast_rain_max_3h_mm", "antecedent_rain_72h_mm", "forecast_soil_moisture_0_7cm",
    "forecast_wet_hours_24h", "forecast_runoff_sum_mm", "forecast_rain_near_tide_peak_mm",
]
FEATURE_QUALITY = [
    "forecast_rain_hours", "antecedent_rain_hours", "forecast_runoff_hours",
    "forecast_rain_near_tide_peak_hours",
]
RAIN_TIDE_STATION = "phu_an"


def utc_day(day):
    midnight = day.tz_localize(LOCAL_TZ).tz_convert("UTC")
    return pd.date_range(midnight, periods=25, freq="h", name="valid_at_utc")


def aggregate_rain(hourly):
    """Aggregate hourly amounts indexed by the end of each interval."""
    complete = len(hourly) == 24 and hourly.notna().all()
    if not complete:
        return (np.nan,) * 4
    return (hourly.sum(), hourly.max(), hourly.rolling(3, min_periods=3).sum().max(),
            int(hourly.ge(0.1).sum()))


def rain_near_peak(rain, midnight, peak_at):
    if pd.isna(peak_at):
        return np.nan, np.nan
    # Use the portion of each hourly rain amount that overlaps the target
    # window, assuming a constant rate within that hour.
    peak_hour = (peak_at - midnight) / pd.Timedelta(hours=1)
    start = np.arange(24)
    weight = np.maximum(0, np.minimum(start + 1, peak_hour + 3) - np.maximum(start, peak_hour - 3))
    active = weight > 0
    values = rain.to_numpy()
    valid = active & np.isfinite(values)
    valid_hours = float(weight[valid].sum())
    if not active.any() or not np.array_equal(active, valid):
        return np.nan, valid_hours
    return float(np.dot(values[valid], weight[valid])), valid_hours


def derive_forecast_features(base, tide, centres, delay_hours):
    days = pd.date_range(START_PADDING, DAYS[-1])
    expected_records = read_records("weather_hcm_old_feature_runs")
    if sorted(record["local_date"] for record in expected_records) != days.strftime("%Y-%m-%d").tolist():
        raise ValueError("Complete the feature archive download before building the weather tables")
    run_paths = {pd.Timestamp(record["params"]["run"], tz="UTC"): record["path"]
                 for record in expected_records if available_asset(record) is not None}
    archive_cache = {}

    def load_locations(path):
        if path not in archive_cache:
            archive_cache[path] = locations_by_ifs_zone(path)
        return archive_cache[path]

    base_keys = base.set_index(KEY)
    phu_an = (tide.loc[tide.station_id.eq(RAIN_TIDE_STATION)]
              .set_index("local_date")["tide_forecast_peak_at_local"])
    delay = pd.Timedelta(hours=delay_hours)
    hourly_frames = []
    daily_rows = []
    for day in days:
        hours = utc_day(day)
        forecast_midnight = hours[0]
        is_padding = day < DAYS[0]
        for lat, lon in centres:
            zone = zone_key(lat, lon)
            if is_padding:
                init = (day - timedelta(days=1)).tz_localize("UTC") + pd.Timedelta(hours=6)
                source = run_paths.get(init)
            else:
                record = base_keys.loc[(zone, day)]
                init, source = record.run_init_utc, record.weather_source
            if pd.notna(init) and init + delay > forecast_midnight:
                init, source = pd.NaT, None
            extra_path = run_paths.get(init)
            primary = load_locations(source).get(zone) if pd.notna(source) else None
            extra = load_locations(extra_path).get(zone)
            if pd.notna(source) and primary is None:
                raise ValueError(f"Missing original IFS location {zone} for {day.date()}")
            if extra_path is not None and extra is None:
                raise ValueError(f"Missing supplemental IFS location {zone} for {day.date()}")
            frame = pd.DataFrame(np.nan, columns=IFS_FIELDS, index=hours)
            if extra is not None:
                supplemental = read_hourly(extra, IFS_FIELDS)
                if supplemental.index[0] != init:
                    raise ValueError(f"Supplemental IFS run time mismatch for {zone} at {init}")
                frame = supplemental.reindex(hours)
            if primary is not None:
                frame["precipitation"] = read_hourly(primary, ["precipitation"]).reindex(hours)["precipitation"]
            location = primary or extra or {}
            frame = frame.reset_index().assign(
                weather_zone_id=zone, local_date=day, requested_lat=lat, requested_lon=lon,
                model="ecmwf_ifs", source_grid_id=zone if location else None,
                source_lat=location.get("latitude"), source_lon=location.get("longitude"),
                run_init_utc=init, assumed_available_at_utc=init + delay, decision_at_utc=forecast_midnight,
                precipitation_source_file=source, supplemental_source_file=extra_path,
            )
            hourly_frames.append(frame)
            rain = frame["precipitation"].iloc[1:]
            runoff = frame["runoff"].iloc[1:]
            rain_sum, rain_peak, rain_3h, wet = aggregate_rain(rain)
            near, near_hours = rain_near_peak(rain, forecast_midnight, phu_an.get(day, pd.NaT))
            daily_rows.append({
                "weather_zone_id": zone, "local_date": day,
                RAIN_SUM: rain_sum, RAIN_PEAK: rain_peak,
                "forecast_rain_max_3h_mm": rain_3h, "forecast_wet_hours_24h": wet,
                "forecast_soil_moisture_0_7cm": frame["soil_moisture_0_to_7cm"].iat[0],
                "forecast_runoff_sum_mm": runoff.sum(min_count=24),
                "forecast_rain_near_tide_peak_mm": near,
                "forecast_rain_near_tide_peak_hours": near_hours,
                "forecast_rain_hours": int(rain.count()), "forecast_runoff_hours": int(runoff.count()),
            })
    daily = pd.DataFrame(daily_rows)
    # Each preceding day uses its own cutoff-eligible run, including the
    # amount for the final hour ending exactly at the current cutoff.
    for source_field, new_field in ((RAIN_SUM, "antecedent_rain_72h_mm"),
                                    ("forecast_rain_hours", "antecedent_rain_hours")):
        daily[new_field] = daily.groupby("weather_zone_id")[source_field].transform(
            lambda values: values.shift(1).rolling(3, min_periods=3).sum()
        )
    selected = daily.loc[daily.local_date.isin(DAYS)].reset_index(drop=True)
    return pd.concat(hourly_frames, ignore_index=True), selected


def derive_historical_daily(hourly, centres):
    rows = []
    histories = {
        (dataset, zone): group.set_index("valid_at_utc")
        for (dataset, zone), group in hourly.groupby(["dataset", "weather_zone_id"])
    }
    for day in DAYS:
        hours = utc_day(day)
        for lat, lon in centres:
            zone = zone_key(lat, lon)
            record = {"weather_zone_id": zone, "local_date": day}
            for dataset, rain_prefix in (("era5", "historical_rain"), ("era5_land", None),
                                         ("ifs_historical_forecast", "historical_forecast_rain")):
                history = histories.get((dataset, zone))
                if history is None:
                    continue
                record[f"{dataset}_grid_id"] = history.source_grid_id.iat[0]
                data = history.reindex(hours)
                if rain_prefix is not None:
                    rain = data.precipitation.iloc[1:]
                    record[f"{rain_prefix}_sum_mm"], _, record[f"{rain_prefix}_max_3h_mm"], _ = aggregate_rain(rain)
                    record[f"{rain_prefix}_hours"] = int(rain.count())
                if dataset == "era5":
                    instantaneous = data.iloc[:-1]
                    for feature, field, method in (
                        ("historical_temperature_mean_c", "temperature_2m", "mean"),
                        ("historical_humidity_mean_pct", "relative_humidity_2m", "mean"),
                        ("historical_pressure_min_hpa", "pressure_msl", "min"),
                        ("historical_wind_max_ms", "wind_speed_10m", "max"),
                    ):
                        series = instantaneous[field]
                        record[feature] = series.agg(method) if series.notna().all() else np.nan
                if dataset == "era5_land":
                    record["historical_soil_moisture_0_7cm"] = data.soil_moisture_0_to_7cm.iat[0]
            rows.append(record)
    return pd.DataFrame(rows)
