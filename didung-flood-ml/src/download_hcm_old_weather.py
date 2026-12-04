"""Cache IFS Single Runs for the native weather grid around pre-merger HCMC."""

from datetime import timedelta
import json
from time import sleep
from zipfile import ZipFile

import geopandas as gpd
import numpy as np
import requests

from download_data import DAYS, RAW, TIMEOUT, file_record, report, write_json

URL = "https://single-runs-api.open-meteo.com/v1/forecast"
COMMON = {"models": "ecmwf_ifs", "hourly": "precipitation", "timezone": "UTC",
          "forecast_days": 3, "cell_selection": "nearest"}
WEATHER_DIR = RAW / "weather" / "hcm_old"
BOUNDARY_ARCHIVE = RAW / "boundaries" / "gadm41_VNM_1.json.zip"


def payload(client, options, target):
    if target.is_file():
        return json.loads(target.read_text(encoding="utf-8"))
    response = client.get(URL, params=COMMON | options, timeout=TIMEOUT)
    response.raise_for_status()
    result = response.json()
    if not isinstance(result, list) or not result:
        raise ValueError("Expected a nonempty list of IFS locations")
    write_json(target, result)
    return result


def main():
    # Discover the actual IFS centres from the bounding-box response once.
    with ZipFile(BOUNDARY_ARCHIVE) as archive, archive.open("gadm41_VNM_1.json") as member:
        provinces = gpd.read_file(member)
    city = provinces.loc[provinces.GID_1.eq("VNM.25_1")].to_crs(32648).geometry.item()
    with requests.Session() as client:
        discovery = payload(
            client,
            {"bounding_box": "10.30,106.29,11.21,107.08", "run": "2025-08-31T06:00"},
            WEATHER_DIR / "grid_discovery.json",
        )
    centres = sorted({(x["latitude"], x["longitude"]) for x in discovery})
    projected = gpd.GeoSeries(
        gpd.points_from_xy([p[1] for p in centres], [p[0] for p in centres]), crs=4326
    ).to_crs(32648)
    # Keep a stable, geographically spread subset to fit the archive quota.
    interior = np.flatnonzero(projected.covered_by(city).to_numpy())
    xy = np.column_stack((projected.x, projected.y))
    reference = city.representative_point()
    chosen = [int(interior[np.argmin(projected.iloc[interior].distance(reference))])]
    for _ in range(min(16, len(interior)) - 1):
        distance = np.linalg.norm(xy[interior, None] - xy[chosen], axis=2).min(axis=1)
        chosen.append(int(interior[np.argmax(distance)]))
    points = sorted(centres[i] for i in chosen)
    write_json(WEATHER_DIR / "hcm_old_ifs_grid.json", {"centres": points, "source": URL})
    scope = {"area": "pre-merger HCMC", "model": "ecmwf_ifs", "locations": len(points),
             "first_local_date": DAYS[0].isoformat(), "last_local_date": DAYS[-1].isoformat()}
    coords = {key: ",".join(str(point[i]) for point in points)
              for i, key in enumerate(("latitude", "longitude"))}

    def fetch(day):
        # Previous-day 06 UTC is the latest IFS cycle allowed at midnight ICT
        # under the pilot's six-hour publication-lag assumption.
        prior = day - timedelta(days=1)
        init = f"{prior.isoformat()}T06:00"
        target = WEATHER_DIR / f"{prior:%Y%m%d}T0600Z.json"
        options = coords | {"run": init}
        cached = target.is_file()
        params = COMMON | ({"run": init} if cached else options)
        record = {"params": params, "source": URL, "cache_reused": cached}
        try:
            with requests.Session() as client:
                rows = payload(client, options, target)
            return record | file_record(target) | {"status": "downloaded", "locations": len(rows)}
        except (OSError, ValueError, requests.RequestException) as error:
            return record | {"status": "error", "detail": str(error)}

    print(f"{len(points)} requested native grid locations × {len(DAYS)} days", flush=True)
    records = []
    for day in DAYS:
        prior = day - timedelta(days=1)
        cached = (WEATHER_DIR / f"{prior:%Y%m%d}T0600Z.json").is_file()
        if not cached:
            sleep(2.5)
        record = fetch(day)
        if record["status"] == "error" and "429 Client Error" in record["detail"]:
            sleep(60)
            record = fetch(day)
        records.append(record)
        if len(records) % 10 == 0:
            report("weather_hcm_old", records, scope=scope)
            print(f"{len(records)} runs checked", flush=True)
    report("weather_hcm_old", records, scope=scope)
    print(f"{sum(r['status'] == 'downloaded' for r in records)}/{len(records)} runs cached")


if __name__ == "__main__":
    main()
