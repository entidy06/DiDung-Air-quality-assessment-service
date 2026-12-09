"""Prepare time-valid regional rain and tide inputs without flood labels."""

import json
import subprocess

import geopandas as gpd
import numpy as np
import pandas as pd

from download_data import ROOT
from download_hcm_old_weather import WEATHER_DIR
from hcm_old_geography import METRIC_CRS
from hcm_old_tide import FORECAST_COLUMNS, STATIONS, parse_bulletin
from preprocess_data import DAYS, LOCAL_TZ, available_asset, daily_forecast, read_records

RAIN = ["forecast_rain_sum_mm", "forecast_rain_max_hour_mm"]
TIDE = [f"tide_{station}_peak_m" for station in STATIONS]


def zone_key(lat, lon):
    return f"ifs:{lat:.5f}:{lon:.5f}"


def weather_forcing(delay_hours, issues):
    manifest = json.loads((WEATHER_DIR / "hcm_old_ifs_grid.json").read_text(encoding="utf-8"))
    centres = {zone_key(lat, lon): (lat, lon) for lat, lon in manifest["centres"]}
    runs = {zone: {} for zone in centres}
    records = read_records("weather_hcm_old")
    for record in records:
        init = pd.Timestamp(record["params"]["run"], tz="UTC")
        path = available_asset(record)
        if path is None:
            issues.append({"source": "ifs", "run": str(init), "issue": "missing_archive"})
            continue
        for location in json.loads(path.read_text(encoding="utf-8")):
            zone = zone_key(location["latitude"], location["longitude"])
            if zone not in runs:
                continue
            hourly = location["hourly"]
            hours = pd.to_datetime(hourly["time"], utc=True)
            rain = pd.to_numeric(pd.Series(hourly["precipitation"]), errors="coerce")
            if (location["utc_offset_seconds"] != 0
                    or location["hourly_units"]["precipitation"] != "mm"
                    or len(hours) != len(rain) or not len(hours) or hours[0] != init
                    or hours.has_duplicates or hours.hasnans or init in runs[zone]):
                raise ValueError(f"Invalid or duplicate IFS series for {zone} at {init}")
            rain = rain.where(np.isfinite(rain) & rain.ge(0))
            runs[zone][init] = (pd.Series(rain.to_numpy(), index=hours), str(path.relative_to(ROOT)))
    if not any(runs.values()):
        raise ValueError("No archived runs matched the configured IFS locations")
    frames = []
    for zone, (lat, lon) in centres.items():
        frame = daily_forecast(runs[zone], ("ecmwf_ifs", lat, lon), delay_hours)
        frames.append(frame.assign(weather_zone_id=zone))
    return pd.concat(frames, ignore_index=True)


def assign_weather_zones(cells, weather):
    """Use the same nearest sampled grid centre on all dates."""
    sites = weather[["weather_zone_id", "weather_lat", "weather_lon"]].drop_duplicates()
    geographic = gpd.GeoSeries(
        gpd.points_from_xy(sites.weather_lon, sites.weather_lat), crs=4326
    ).to_crs(METRIC_CRS)
    centres = gpd.GeoSeries(
        gpd.points_from_xy(cells.cell_lon, cells.cell_lat), crs=4326
    ).to_crs(METRIC_CRS)
    distances = np.hypot(centres.x.to_numpy()[:, None] - geographic.x.to_numpy(),
                         centres.y.to_numpy()[:, None] - geographic.y.to_numpy())
    nearest = distances.argmin(axis=1)
    cells["weather_zone_id"] = sites.weather_zone_id.to_numpy()[nearest]
    cells["weather_grid_distance_m"] = distances[np.arange(len(cells)), nearest].astype("float32")


def tide_forcing(issues):
    grid = pd.MultiIndex.from_product([STATIONS, DAYS], names=["station_id", "local_date"])
    frames = []
    for record in read_records("tide_hcm"):
        path = available_asset(record)
        if path is None:
            issues.append({"source": "tide", "day": record["day"], "issue": "unavailable_pdf"})
            continue
        try:
            frames.append(parse_bulletin(path, record["day"], record["source"]))
        except (ValueError, OSError, subprocess.CalledProcessError) as error:
            issues.append({"source": "tide", "day": record["day"], "issue": str(error)})
    forecasts = (pd.concat(frames, ignore_index=True) if frames else
                 pd.DataFrame(columns=FORECAST_COLUMNS))
    forecasts["local_date"] = pd.to_datetime(forecasts.local_date).astype(DAYS.dtype)
    forecasts["issued_at_local"] = pd.to_datetime(forecasts.issued_at_local, utc=True).dt.tz_convert(LOCAL_TZ)
    forecasts["tide_forecast_peak_at_local"] = pd.to_datetime(
        forecasts.tide_forecast_peak_at_local, utc=True
    ).dt.tz_convert(LOCAL_TZ)
    forecast_midnight = forecasts.local_date.dt.tz_localize(LOCAL_TZ)
    forecasts = forecasts.loc[
        forecasts.local_date.isin(DAYS) & forecasts.issued_at_local.le(forecast_midnight)
    ]
    latest = (forecasts.sort_values("issued_at_local")
              .drop_duplicates(["station_id", "local_date"], keep="last")
              .set_index(["station_id", "local_date"]).reindex(grid).reset_index())
    return latest


def combine_forcing(weather, tide):
    by_station = tide.pivot(index="local_date", columns="station_id", values="tide_forecast_peak_m")
    by_station = by_station.rename(columns={station: f"tide_{station}_peak_m" for station in STATIONS})
    forcing = weather.merge(by_station, left_on="local_date", right_index=True, validate="many_to_one")
    forcing["rain_ready"] = forcing[RAIN].notna().all(axis=1)
    forcing["rain_tide_ready"] = forcing["rain_ready"] & forcing[TIDE].notna().all(axis=1)
    return forcing
