"""Build zone-level weather features without materializing the cell grid by slot."""

import numpy as np
import pandas as pd

from hcm_old_3h_evidence import SLOT_KEY
from preprocess_data import DAYS, LOCAL_TZ

ZONE_DAY_KEY = ["weather_zone_id", "local_date"]
ZONE_SLOT_KEY = ["weather_zone_id", *SLOT_KEY]
HISTORICAL_DATASETS = ("era5", "era5_land", "ifs_historical_forecast")
INSTANTANEOUS_HISTORY = {
    "temperature_2m": ("temperature_mean_c", "mean"),
    "relative_humidity_2m": ("humidity_mean_pct", "mean"),
    "pressure_msl": ("pressure_min_hpa", "min"),
    "wind_speed_10m": ("wind_max_ms", "max"),
    "soil_moisture_0_to_7cm": ("soil_moisture_mean", "mean"),
}


def make_slots():
    timeline = pd.date_range(DAYS[0].tz_localize(LOCAL_TZ), periods=len(DAYS) * 8, freq="3h")
    start = pd.Series(timeline.as_unit("us"))
    end = start + pd.Timedelta(hours=3)
    return pd.DataFrame({
        "local_date": start.dt.tz_localize(None).dt.normalize().astype(DAYS.dtype),
        "slot_id": (start.dt.hour // 3).astype("int8"),
        "slot_start_local": start, "slot_end_local": end,
        "slot_start_utc": start.dt.tz_convert("UTC"), "slot_end_utc": end.dt.tz_convert("UTC"),
    })


def slot_start_utc(timestamps):
    return timestamps.dt.tz_convert(LOCAL_TZ).dt.floor("3h").dt.tz_convert("UTC")


def rain_by_slot(hourly, group_key):
    amounts = hourly.precipitation.where(np.isfinite(hourly.precipitation) & hourly.precipitation.ge(0))
    rain = hourly[group_key].assign(precipitation=amounts, wet_hour=amounts.ge(0.1))
    grouped = rain.groupby(group_key)
    count = grouped.precipitation.count()
    complete = count.eq(3)
    return pd.DataFrame({
        "rain_hours": count,
        "rain_sum_mm": grouped.precipitation.sum(min_count=3),
        "rain_max_hour_mm": grouped.precipitation.max().where(complete),
        "wet_hours": grouped.wet_hour.sum().where(complete).astype("Int8"),
    })


def build_forecast_slots(hourly, daily, zones, slots):
    panel = pd.DataFrame({"weather_zone_id": zones}).merge(slots[SLOT_KEY + ["slot_start_utc"]], how="cross")
    metadata = ["run_init_utc", "assumed_available_at_utc", "decision_at_utc", "availability_basis", "weather_model"]
    daily = daily.assign(local_date=pd.to_datetime(daily.local_date).astype(DAYS.dtype))
    base_keys = panel[ZONE_DAY_KEY].drop_duplicates()
    if (daily.duplicated(ZONE_DAY_KEY).any()
            or not pd.MultiIndex.from_frame(base_keys).symmetric_difference(
                pd.MultiIndex.from_frame(daily[ZONE_DAY_KEY])
            ).empty):
        raise ValueError("Daily forecast does not cover the expected zone-day keys")
    midnight = daily.local_date.dt.tz_localize(LOCAL_TZ).dt.tz_convert("UTC")
    if not daily.decision_at_utc.eq(midnight).all():
        raise ValueError("Daily forecast decisions must be at local midnight")
    if daily.assumed_available_at_utc.gt(midnight).any():
        raise ValueError("Daily forecast includes a run unavailable at its decision time")

    hourly = hourly.assign(local_date=pd.to_datetime(hourly.local_date).astype(DAYS.dtype))
    hourly = hourly.loc[hourly.local_date.isin(DAYS)].copy()
    if hourly.duplicated([*ZONE_DAY_KEY, "valid_at_utc"]).any():
        raise ValueError("Duplicate hourly forecast key")
    checked = hourly.merge(daily[ZONE_DAY_KEY + metadata[:3]], on=ZONE_DAY_KEY,
                           how="left", validate="many_to_one", suffixes=("", "_daily"))
    for field in metadata[:3]:
        left, right = checked[field], checked[field + "_daily"]
        if not (left.eq(right) | (left.isna() & right.isna())).all():
            raise ValueError(f"Hourly {field} differs from the selected daily forecast run")
    offset = (hourly.valid_at_utc - hourly.decision_at_utc) / pd.Timedelta(hours=1)
    if not (offset.between(0, 24) & offset.mod(1).eq(0)).all():
        raise ValueError("Hourly forecast outside the local day or off its hourly grid")
    # The hour ending at midnight belongs to the previous day. The value
    # ending exactly at 03:00 belongs to the slot that starts at 00:00.
    usable = hourly.assumed_available_at_utc.le(hourly.decision_at_utc) & hourly.run_init_utc.notna()
    hourly = hourly.loc[offset.gt(0) & usable].copy()
    hourly["slot_id"] = ((offset.loc[hourly.index] - 1) // 3).astype("int8")
    rain = rain_by_slot(hourly, ZONE_SLOT_KEY).add_prefix("forecast_")
    runoff = hourly.runoff.where(np.isfinite(hourly.runoff) & hourly.runoff.ge(0))
    grouped = hourly.assign(runoff=runoff).groupby(ZONE_SLOT_KEY).runoff
    rain["forecast_runoff_hours"] = grouped.count()
    rain["forecast_runoff_sum_mm"] = grouped.sum(min_count=3)
    result = (panel.drop(columns="slot_start_utc").merge(daily[ZONE_DAY_KEY + metadata],
              on=ZONE_DAY_KEY, validate="many_to_one")
              .merge(rain.reset_index(), on=ZONE_SLOT_KEY, how="left", validate="one_to_one"))
    for col in ("forecast_rain_hours", "forecast_runoff_hours"):
        result[col] = result[col].fillna(0).astype("int8")
    result["rain_ready"] = result.forecast_rain_hours.eq(3)

    daily_rain = (result.groupby(ZONE_DAY_KEY).forecast_rain_sum_mm.sum(min_count=8)
                  .reset_index().merge(daily[ZONE_DAY_KEY + ["forecast_rain_sum_mm"]],
                                     on=ZONE_DAY_KEY, validate="one_to_one", suffixes=("_slots", "_day")))
    comparable = daily_rain.dropna()
    mismatched = ~np.isclose(comparable.forecast_rain_sum_mm_slots, comparable.forecast_rain_sum_mm_day)
    if mismatched.any():
        raise ValueError("Rain total over eight slots differs from the existing daily value")
    return result, int(len(comparable))


def build_historical_slots(hourly, zones, slots):
    series_key = ["dataset", "weather_zone_id"]
    key = [*series_key, "slot_start_utc"]
    if (hourly.duplicated([*series_key, "valid_at_utc"]).any()
            or not hourly.dataset.isin(HISTORICAL_DATASETS).all()
            or not hourly.weather_zone_id.isin(zones).all()
            or not hourly.valid_at_utc.eq(hourly.valid_at_utc.dt.floor("h")).all()):
        raise ValueError("Unexpected historical hourly keys")
    source_fields = ["source_grid_id", "source_file", "source_url"]
    sources = hourly[series_key + source_fields].drop_duplicates()
    if sources.duplicated(series_key).any():
        raise ValueError("A historical zone/dataset series has mixed grid or file provenance")
    rain = rain_by_slot(hourly.assign(
        slot_start_utc=slot_start_utc(hourly.valid_at_utc - pd.Timedelta(hours=1))
    ), key).add_prefix("historical_")

    instant = hourly.assign(slot_start_utc=slot_start_utc(hourly.valid_at_utc))
    fields = list(INSTANTANEOUS_HISTORY)
    instant[fields] = instant[fields].where(np.isfinite(instant[fields]))
    grouped = instant.groupby(key)
    instant_stats = pd.DataFrame(index=grouped.size().index)
    for field, (column, method) in INSTANTANEOUS_HISTORY.items():
        n_samples = grouped[field].count()
        instant_stats[f"historical_{column}_samples"] = n_samples
        instant_stats[f"historical_{column}"] = grouped[field].agg(method).where(n_samples.eq(3))
    features = rain.join(instant_stats, how="outer", validate="one_to_one")
    panel = (pd.DataFrame({"dataset": HISTORICAL_DATASETS})
             .merge(pd.DataFrame({"weather_zone_id": zones}), how="cross")
             .merge(slots[SLOT_KEY + ["slot_start_utc"]], how="cross"))
    history = (panel.merge(features.reset_index(), on=key, how="left", validate="one_to_one")
               .merge(sources, on=series_key, how="left", validate="many_to_one")
               .drop(columns="slot_start_utc"))
    count_cols = ["historical_rain_hours", *[f"historical_{v[0]}_samples" for v in INSTANTANEOUS_HISTORY.values()]]
    history[count_cols] = history[count_cols].fillna(0).astype("int8")
    return history
