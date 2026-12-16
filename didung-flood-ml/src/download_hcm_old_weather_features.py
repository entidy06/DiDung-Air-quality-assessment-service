"""Cache archived IFS runs and independent historical weather for feature engineering."""

from datetime import timedelta
import json
from time import sleep

import requests

from download_data import DAYS, TIMEOUT, file_record, report, write_json
from download_hcm_old_weather import URL as SINGLE_RUN_URL, WEATHER_DIR

FEATURE_WEATHER_DIR = WEATHER_DIR / "feature_inputs"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HISTORICAL_FORECAST_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
START_PADDING = DAYS[0] - timedelta(days=3)
IFS_FIELDS = ("precipitation", "soil_moisture_0_to_7cm", "runoff")
ERA5_FIELDS = ("precipitation", "temperature_2m", "relative_humidity_2m", "pressure_msl",
               "wind_speed_10m")
HISTORIES = {
    "era5": (ARCHIVE_URL, "era5", ERA5_FIELDS),
    "era5_land": (ARCHIVE_URL, "era5_land", ("soil_moisture_0_to_7cm",)),
    "ifs_historical_forecast": (HISTORICAL_FORECAST_URL, "ecmwf_ifs", ("precipitation",)),
}


def fetch(client, url, params, target, expected_locations):
    record = {"source": url, "params": params}
    try:
        if target.is_file():
            payload = json.loads(target.read_text(encoding="utf-8"))
        else:
            response = client.get(url, params=params, timeout=TIMEOUT)
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "60")
                sleep(max(60, int(retry_after)) if retry_after.isdigit() else 60)
                response = client.get(url, params=params, timeout=TIMEOUT)
            response.raise_for_status()
            payload = response.json()
        if not isinstance(payload, list) or len(payload) != expected_locations:
            raise ValueError(f"Expected {expected_locations} response locations")
        fields = params["hourly"].split(",")
        ids = [location.get("location_id", i) for i, location in enumerate(payload)]
        if sorted(ids) != list(range(expected_locations)):
            raise ValueError("Duplicate or unknown Open-Meteo location ID")
        if any(row.get("utc_offset_seconds") != 0 or not row.get("hourly", {}).get("time")
               or not set(fields).issubset(row["hourly"]) for row in payload):
            raise ValueError("Open-Meteo response is missing a requested UTC series")
        if not target.is_file():
            write_json(target, payload)
        return record | file_record(target) | {"status": "downloaded"}
    except (requests.RequestException, ValueError, KeyError, OSError) as error:
        # Record only the status for HTTP failures so the per-location URL does
        # not bloat the manifest's error field.
        response = getattr(error, "response", None)
        detail = f"HTTP {response.status_code}" if response is not None else str(error)
        return record | {"status": "error", "detail": detail}


def main():
    targets = json.loads((WEATHER_DIR / "hcm_old_ifs_grid.json").read_text())["centres"]
    coordinates = {name: ",".join(str(point[i]) for point in targets)
                   for i, name in enumerate(("latitude", "longitude"))}
    common = coordinates | {"timezone": "UTC", "cell_selection": "nearest"}
    scope = {"area": "pre-merger HCMC", "locations": len(targets),
             "first_local_date": START_PADDING.isoformat(), "last_local_date": DAYS[-1].isoformat()}
    histories = []
    runs = []
    with requests.Session() as client:
        for name, (url, model, fields) in HISTORIES.items():
            options = common | {
                # Midnight in HCMC falls on the preceding UTC date.
                "start_date": (START_PADDING - timedelta(days=1)).isoformat(),
                "end_date": DAYS[-1].isoformat(), "models": model, "hourly": ",".join(fields),
                "wind_speed_unit": "ms",
            }
            target = FEATURE_WEATHER_DIR / f"{name}.json"
            record = fetch(client, url, options, target, len(targets)) | {"dataset": name}
            histories.append(record)
            print(f"{name}: {record['status']}", flush=True)
        report("weather_hcm_old_histories", histories, scope=scope)

        all_days = [DAYS[0] - timedelta(days=i) for i in (3, 2, 1)] + DAYS
        print(f"Archiving {len(all_days)} runs × {len(targets)} IFS locations", flush=True)
        for day in all_days:
            prior = day - timedelta(days=1)
            run = f"{prior.isoformat()}T06:00"
            options = common | {"run": run, "models": "ecmwf_ifs", "forecast_hours": 36,
                                "hourly": ",".join(IFS_FIELDS)}
            target = FEATURE_WEATHER_DIR / "single_runs" / f"{prior:%Y%m%d}T0600Z.json"
            if not target.is_file():
                sleep(3)
            record = fetch(client, SINGLE_RUN_URL, options, target, len(targets))
            if record["status"] == "error" and day < DAYS[0]:
                # The 72-hour feature can still use precipitation on dates
                # with no archived soil moisture or runoff.
                rain_target = target.with_name(f"{target.stem}-rain.json")
                fallback = fetch(client, SINGLE_RUN_URL, options | {"hourly": "precipitation"},
                                 rain_target, len(targets))
                if fallback["status"] == "downloaded":
                    record = fallback | {"extra_fields_error": record["detail"]}
            runs.append(record | {"local_date": day.isoformat()})
            if len(runs) % 10 == 0:
                report("weather_hcm_old_feature_runs", runs, scope=scope)
                print(f"{len(runs)} runs checked", flush=True)
    report("weather_hcm_old_feature_runs", runs, scope=scope)


if __name__ == "__main__":
    main()
