"""Read Open-Meteo time series with a stable grid ID, source path and units."""

import json

import numpy as np
import pandas as pd

from download_data import ROOT
from download_hcm_old_weather import WEATHER_DIR
from hcm_old_forcing import zone_key
from preprocess_data import available_asset, read_records

UNITS = {
    "precipitation": "mm", "runoff": "mm", "soil_moisture_0_to_7cm": "m³/m³",
    "temperature_2m": "°C", "relative_humidity_2m": "%", "pressure_msl": "hPa",
    "wind_speed_10m": "m/s",
}


def weather_centres():
    config = json.loads((WEATHER_DIR / "hcm_old_ifs_grid.json").read_text(encoding="utf-8"))
    return [tuple(point) for point in config["centres"]]


def read_hourly(location, fields):
    hourly = location["hourly"]
    hours = pd.DatetimeIndex(pd.to_datetime(hourly["time"], utc=True), name="valid_at_utc")
    if (location["utc_offset_seconds"] != 0 or not len(hours) or hours.hasnans
            or hours.has_duplicates or not hours.is_monotonic_increasing):
        raise ValueError("Invalid UTC hourly time axis")
    data = pd.DataFrame(index=hours)
    for field in fields:
        if field not in hourly:
            data[field] = np.nan
            continue
        if location["hourly_units"][field] != UNITS[field] or len(hourly[field]) != len(hours):
            raise ValueError(f"Unexpected length or units for Open-Meteo {field}")
        values = pd.to_numeric(pd.Series(hourly[field]), errors="coerce")
        valid = np.isfinite(values)
        if field in {"precipitation", "runoff", "wind_speed_10m"}:
            valid &= values.ge(0)
        if field == "soil_moisture_0_to_7cm":
            valid &= values.between(0, 1)
        if field == "relative_humidity_2m":
            valid &= values.between(0, 100)
        if field == "pressure_msl":
            valid &= values.gt(0)
        data[field] = values.where(valid).to_numpy(dtype="float64", na_value=np.nan)
    return data


def locations_by_ifs_zone(relative_path):
    if not relative_path:
        return {}
    locations = json.loads((ROOT / relative_path).read_text(encoding="utf-8"))
    grids = {}
    for location in locations:
        key = zone_key(location["latitude"], location["longitude"])
        if key in grids:
            raise ValueError(f"Repeated native IFS location {key} in {relative_path}")
        grids[key] = location
    return grids


def read_historical_hourly(centres):
    """Keep a mapping from each IFS zone to the returned history grid."""
    frames = []
    for record in read_records("weather_hcm_old_histories"):
        path = available_asset(record)
        if path is None:
            continue
        locations = json.loads(path.read_text(encoding="utf-8"))
        for index, location in enumerate(locations):
            location_id = location.get("location_id", index)
            lat, lon = centres[location_id]
            source_lat = location["latitude"]
            source_lon = location["longitude"]
            # The nearest ERA5 (0.25°) centre can vary by up to about 0.125°
            # in each axis. Larger offsets indicate an invalid location match.
            if abs(source_lat - lat) > 0.15 or abs(source_lon - lon) > 0.15:
                raise ValueError(f"Historical grid mismatch for {record['dataset']} location {location_id}")
            dataset = record["dataset"]
            data = read_hourly(location, record["params"]["hourly"].split(","))
            frames.append(data.reset_index().assign(
                dataset=dataset, weather_zone_id=zone_key(lat, lon),
                source_grid_id=f"{dataset}:{source_lat:.5f}:{source_lon:.5f}",
                requested_lat=lat, requested_lon=lon, source_lat=source_lat, source_lon=source_lon,
                source_file=record["path"], source_url=record["source"],
            ))
    if not frames:
        raise ValueError("No usable historical Open-Meteo data found")
    hourly = pd.concat(frames, ignore_index=True)
    if hourly.duplicated(["dataset", "weather_zone_id", "valid_at_utc"]).any():
        raise ValueError("Duplicate historical hourly key")
    return hourly
