"""Rank IFS zone-slots using only rain and tide available at the day's cutoff."""

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from hcm_old_3h_weather import SLOT_KEY, ZONE_DAY_KEY, ZONE_SLOT_KEY
from preprocess_data import DAYS, LOCAL_TZ

RAIN_SLOT = "forecast_rain_sum_mm"
ANTECEDENT = "antecedent_rain_72h_mm"
PHU_AN_PEAK = "tide_phu_an_peak_m"
MIN_HISTORY = 20
TOP_ZONES = 3
TIDE_ALERT_LEVELS_M = (1.4, 1.5, 1.6)


def local_dates(frame):
    return frame.assign(local_date=pd.to_datetime(frame.local_date).astype(DAYS.dtype))


def percentile(reference, value):
    valid = reference[np.isfinite(reference)]
    if len(valid) < MIN_HISTORY or not np.isfinite(value):
        return np.nan
    return (np.count_nonzero(valid < value) + 0.5 * np.count_nonzero(valid == value)) / len(valid)


def as_of_percentiles(frame, group_key, column):
    def calculate(values):
        series = values.to_numpy(dtype=float, na_value=np.nan)
        return pd.Series([percentile(series[:i], value) for i, value in enumerate(series)], index=values.index)

    return frame.sort_values("local_date").groupby(group_key)[column].transform(calculate)


def tide_context(path, slots, daily):
    peak_history = daily[["local_date", PHU_AN_PEAK]].drop_duplicates().sort_values("local_date")
    if peak_history.local_date.duplicated().any():
        raise ValueError("Phú An daily tide context must be common to all weather zones")
    by_day = {}
    for row in pq.read_table(path, filters=[("station_id", "=", "phu_an")]).to_pylist():
        for item in row["tide_extrema"] or []:
            if item["extreme"] != "peak":
                continue
            day = pd.Timestamp(row["local_date"]).as_unit("ms")
            at = pd.Timestamp(item["at_local"])
            if pd.Timestamp(item["issued_at_local"]) > day.tz_localize(LOCAL_TZ):
                raise ValueError("Tide input was issued after local midnight")
            if at.date() != day.date():
                raise ValueError("Tide input is stored under the wrong local day")
            by_day.setdefault(day, []).append(item)

    rows = []
    for slot in slots.itertuples(index=False):
        prior = peak_history.loc[peak_history.local_date.lt(slot.local_date), PHU_AN_PEAK].to_numpy(dtype=float)
        results = []
        for peak in by_day.get(slot.local_date, []):
            at = peak["at_local"]
            gap = max(slot.slot_start_local - at, at - slot.slot_end_local, pd.Timedelta(0))
            weight = max(0, 1 - gap / pd.Timedelta(hours=3))
            alert = int(np.searchsorted(TIDE_ALERT_LEVELS_M, peak["level_m"], side="right"))
            level = percentile(prior, peak["level_m"])
            basis = "past_peak_percentile"
            if pd.isna(level):
                level, basis = alert / len(TIDE_ALERT_LEVELS_M), "alert_level_warmup"
            results.append((weight * level, weight, peak["level_m"], at, basis, alert, peak))

        record = {key: getattr(slot, key) for key in SLOT_KEY}
        record.update(tide_signal=np.nan, tide_basis="no_eligible_peak", tide_phu_an_level_m=np.nan,
                      tide_slot_proximity=np.nan, tide_peak_at_local=pd.NaT, tide_issued_at_local=pd.NaT,
                      tide_alert_grade=None, tide_source_ref=None)
        if results:
            signal, weight, level, at, basis, alert, peak = max(results, key=lambda item: item[:4])
            record.update(tide_signal=signal, tide_basis=basis, tide_phu_an_level_m=level,
                          tide_slot_proximity=weight, tide_peak_at_local=at, tide_alert_grade=alert,
                          tide_source_ref=peak["source_ref"], tide_issued_at_local=peak["issued_at_local"])
        rows.append(record)
    return pd.DataFrame(rows)


def rank_zones(forecast_path, tide_path, slots_path, daily_path):
    forecast = local_dates(pd.read_parquet(forecast_path))
    slots = local_dates(pd.read_parquet(slots_path))
    daily = local_dates(pd.read_parquet(daily_path, columns=[*ZONE_DAY_KEY, ANTECEDENT, PHU_AN_PEAK]))
    expected = pd.DataFrame({"weather_zone_id": daily.weather_zone_id.unique()}).merge(slots[SLOT_KEY], how="cross")
    if (forecast.duplicated(ZONE_SLOT_KEY).any() or
            not pd.MultiIndex.from_frame(forecast[ZONE_SLOT_KEY]).symmetric_difference(
                pd.MultiIndex.from_frame(expected)).empty):
        raise ValueError("Expected the complete forecast panel by zone and three-hour window")
    midnight = forecast.local_date.dt.tz_localize(LOCAL_TZ).dt.tz_convert("UTC")
    if not forecast.decision_at_utc.eq(midnight).all():
        raise ValueError("Unexpected forecast cutoff")
    if (forecast.rain_ready & (forecast.assumed_available_at_utc.isna()
                              | forecast.assumed_available_at_utc.gt(midnight))).any():
        raise ValueError("A usable rain input has no eligible archived run at midnight")

    daily["antecedent_percentile"] = as_of_percentiles(daily, "weather_zone_id", ANTECEDENT)
    tide = tide_context(tide_path, slots, daily)
    panel = (forecast.merge(slots, on=SLOT_KEY, validate="many_to_one")
             .merge(daily, on=ZONE_DAY_KEY, validate="many_to_one")
             .merge(tide, on=SLOT_KEY, validate="many_to_one"))
    valid_rain = panel[RAIN_SLOT].where(panel.rain_ready)
    panel["valid_rain"] = valid_rain
    p_rain = as_of_percentiles(panel, ["weather_zone_id", "slot_id"], "valid_rain")
    same_slot = panel.groupby(SLOT_KEY).valid_rain
    cross_section = (same_slot.rank(method="average") - 0.5) / same_slot.transform("count")
    panel["rain_basis"] = np.select(
        [valid_rain.isna(), p_rain.notna()], ["missing_forecast", "past_same_zone_slot"],
        default="same_slot_zones_warmup",
    )
    panel["rain_signal"] = (p_rain.fillna(cross_section)
                             * (0.5 + 0.5 * panel.antecedent_percentile.fillna(1))).where(valid_rain.ne(0), 0)
    panel["zone_score"] = panel[["rain_signal", "tide_signal"]].max(axis=1).where(valid_rain.notna())
    panel["priority_mode"] = np.select(
        [valid_rain.isna(), panel.tide_signal.isna()], ["missing_rain", "rain_only_missing_tide"], default="rain_tide",
    )
    panel["rain_only_zone_rank"] = same_slot.rank(method="min", ascending=False).astype("Int8")
    panel["rain_only_zone_selected"] = panel.rain_only_zone_rank.le(TOP_ZONES).fillna(False) & valid_rain.gt(0)

    score_fields = ["zone_score", "rain_signal", RAIN_SLOT]
    ordered = panel.sort_values([*SLOT_KEY, *score_fields, "weather_zone_id"],
                                ascending=[True, True, False, False, False, True])
    ordered["rank_position"] = ordered.groupby(SLOT_KEY).cumcount() + 1
    tied = ordered.groupby([*SLOT_KEY, *score_fields]).rank_position
    ordered["zone_rank"] = tied.transform("min").astype("Int8")
    ordered["zone_tie_count"] = tied.transform("size").astype("Int8")
    ordered["zone_score_tie_count"] = ordered.groupby([*SLOT_KEY, "zone_score"]).zone_rank.transform("count")
    ordered["zone_selected"] = ordered.zone_rank.le(TOP_ZONES).fillna(False) & ordered.zone_score.gt(0)
    return ordered.drop(columns=["rank_position", "valid_rain"]), daily
