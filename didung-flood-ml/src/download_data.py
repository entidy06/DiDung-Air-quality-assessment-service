"""Download raw data for the September–November 2025 HCMC flood EDA pilot."""

import argparse
import csv
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
START, END = date(2025, 9, 1), date(2025, 11, 30)
DAYS = [START + timedelta(days=i) for i in range((END - START).days + 1)]
BBOX = "106.63,10.73,106.72,10.82"
TILE = "h28v07"
TIMEOUT = (10, 45)


def session():
    client = requests.Session()
    client.mount("https://", HTTPAdapter(max_retries=Retry(
        total=2, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504)
    )))
    return client


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".part")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def digest(path, method):
    with path.open("rb") as file:
        return hashlib.file_digest(file, method).hexdigest()


def file_record(path):
    return {
        "path": str(path.relative_to(ROOT)),
        "bytes": path.stat().st_size,
        "sha256": digest(path, "sha256"),
        "saved_at_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
    }


def report(source, records, *, scope=None):
    metadata = ({"pilot": {"start": START.isoformat(), "end": END.isoformat(), "bbox": BBOX}}
                if scope is None else {"scope": scope})
    write_json(ROOT / "data" / "manifests" / f"{source}.json", metadata | {"records": records})
    statuses = sorted({row["status"] for row in records})
    print(source, {status: sum(row["status"] == status for row in records)
                   for status in statuses}, flush=True)
    return any(row["status"] in {"error", "requires_auth", "not_listed"} for row in records)


def weather():
    directory = RAW / "weather"
    common = {"latitude": 10.7769, "longitude": 106.7009, "models": "ecmwf_ifs",
              "timezone": "UTC", "hourly": "precipitation"}
    history_start = START - timedelta(days=3)
    historical = ("historical_forecast", "historical-forecast-api",
                  {"start_date": history_start.isoformat(), "end_date": END.isoformat()},
                  datetime.combine(history_start, time()), (len(DAYS) + 3) * 24)
    runs = []
    for day in DAYS:
        for hour in (0, 6, 12, 18):
            initialized = datetime.combine(day, time(hour))
            run = initialized.isoformat(timespec="minutes")
            runs.append((f"single_runs/{day:%Y%m%d}T{hour:02d}00Z", "single-runs-api",
                         {"run": run, "forecast_days": 3}, initialized, 72))

    def fetch(job):
        name, host, options, first, count = job
        url = f"https://{host}.open-meteo.com/v1/forecast"
        params = common | options
        record = {"source": url, "params": params}
        path = directory / f"{name}.json"
        try:
            if path.exists():
                payload = json.loads(path.read_text(encoding="utf-8"))
            else:
                with session() as client:
                    response = client.get(url, params=params, timeout=TIMEOUT)
                    response.raise_for_status()
                    payload = response.json()

            hourly = payload["hourly"]
            expected = [(first + timedelta(hours=i)).isoformat(timespec="minutes")
                        for i in range(count)]
            if (hourly["time"] != expected or len(hourly["precipitation"]) != count
                    or payload["utc_offset_seconds"] != 0
                    or payload["hourly_units"]["precipitation"] != "mm"):
                raise ValueError("Unexpected hourly timestamps, precipitation length, or units")
            if not path.exists():
                write_json(path, payload)
            return record | file_record(path) | {
                "status": "downloaded",
                "rows": count,
                "missing_precipitation": hourly["precipitation"].count(None),
                "returned_location": [payload["latitude"], payload["longitude"]],
            }
        except (requests.RequestException, OSError, ValueError, KeyError) as error:
            return record | {"status": "error", "detail": str(error)}

    history = fetch(historical)
    report("weather", [history])
    records = [history]
    with ThreadPoolExecutor(max_workers=3) as workers:
        for record in workers.map(fetch, runs):
            records.append(record)
            if (len(records) - 1) % 30 == 0:
                report("weather", records)

    sample = "single_runs/20251001T0600Z"
    for name, output, run in (("historical_forecast", "historical_forecast.csv", None),
                              (sample, "forecast_run_sample.csv", "2025-10-01T06:00")):
        source = directory / f"{name}.json"
        if not any(row.get("path") == str(source.relative_to(ROOT)) for row in records):
            continue
        hourly = json.loads(source.read_text(encoding="utf-8"))["hourly"]
        destination = directory / output
        temporary = destination.with_suffix(".csv.part")
        with temporary.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            header = ["time", "precipitation"]
            if run:
                header.append("forecast_run")
            writer.writerow(header)
            for timestamp, rain in zip(hourly["time"], hourly["precipitation"], strict=True):
                writer.writerow([timestamp, rain, run] if run else [timestamp, rain])
        temporary.replace(destination)
    return report("weather", records)


def download_asset(url, path, *, client, size=None, md5=None, signature=None):
    def valid(file):
        if size is not None and file.stat().st_size != size:
            return False
        if signature is not None:
            with file.open("rb") as stream:
                if stream.read(len(signature)) != signature:
                    return False
        return md5 is None or digest(file, "md5") == md5

    if path.exists() and valid(path):
        return file_record(path)

    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".part")
    try:
        with client.get(url, stream=True, timeout=TIMEOUT) as response:
            if any(urlsplit(hop.headers.get("Location", "")).path.startswith("/profiles/licenses/")
                   for hop in response.history):
                raise PermissionError("LAADS redirected the download to its license flow")
            if (response.status_code in (401, 403)
                    or urlsplit(response.url).hostname == "urs.earthdata.nasa.gov"):
                raise PermissionError("Download requires an authorized NASA Earthdata token")
            response.raise_for_status()
            with temp.open("wb") as file:
                for chunk in response.iter_content(1024 * 1024):
                    file.write(chunk)
        if not valid(temp):
            raise ValueError("Downloaded file did not match the expected format, size, or MD5")
        if path.suffix == ".zip":
            with ZipFile(temp) as archive:
                if archive.testzip() is not None:
                    raise ValueError("ZIP CRC check failed")
        temp.replace(path)
        return file_record(path)
    finally:
        temp.unlink(missing_ok=True)


def ird():
    directory = RAW / "ird"
    base = "https://dataverse.ird.fr"
    doi = "doi:10.23708/8Y16HU"
    with session() as client:
        response = client.get(f"{base}/api/datasets/:persistentId/",
                              params={"persistentId": doi}, timeout=TIMEOUT)
        response.raise_for_status()
        payload = response.json()
        publication = payload["data"]["latestVersion"]
        version = f'{publication["versionNumber"]}.{publication["versionMinorNumber"]}'
        metadata_path = directory / "dataset_metadata.json"
        write_json(metadata_path, payload)
        records = [file_record(metadata_path) | {"status": "downloaded", "source": response.url}]
        for item in publication["files"]:
            asset = item["dataFile"]
            url = f'{base}/api/access/datafile/{asset["id"]}?format=original'
            path = directory / (item.get("directoryLabel") or "") / asset["filename"]
            checksum = asset["checksum"]["value"]
            record = {"source": url, "doi": doi, "version": version,
                      "license": publication["license"]["name"], "source_md5": checksum}
            try:
                records.append(record | download_asset(
                    url, path, client=client,
                    size=asset.get("originalFileSize", asset["filesize"]), md5=checksum
                ) | {"status": "downloaded"})
            except (requests.RequestException, OSError, ValueError) as error:
                records.append(record | {"status": "error", "detail": str(error)})
    return report("ird", records)


def cmr_granules(**params):
    url = "https://cmr.earthdata.nasa.gov/search/granules.umm_json"
    with session() as client:
        response = client.get(url, params={"bounding_box": BBOX, "page_size": 100, **params},
                              timeout=TIMEOUT)
        response.raise_for_status()
        payload = response.json()
        if payload["hits"] != len(payload["items"]):
            raise ValueError("CMR results exceed the requested page")
        return response.url, payload


def nasadem_inventory():
    url, payload = cmr_granules(short_name="NASADEM_HGT", version="001")
    write_json(RAW / "nasadem" / "cmr_metadata.json", payload)
    records = []
    for item in payload["items"]:
        granule = item["umm"]
        links = [link["URL"] for link in granule["RelatedUrls"]
                 if link["Type"] == "GET DATA" and link["URL"].endswith(".zip")]
        for link in links:
            records.append({"source": link, "catalog": url, "version": "001",
                            "granule": granule["GranuleUR"], "concept_id": item["meta"]["concept-id"]})
    if not records:
        raise ValueError("No NASADEM ZIP links found for the pilot bounding box")
    return records


def viirs():
    records = []
    for name in ("VCDWD_L3_NRT", "VCDWD_L3_F1_NRT"):
        url, payload = cmr_granules(short_name=name,
            temporal=f"{START}T00:00:00Z,{END}T23:59:59Z")
        path = RAW / "viirs" / f"{name}_cmr_metadata.json"
        write_json(path, payload)
        records.append(file_record(path) | {"source": url, "product": name, "hits": payload["hits"],
                       "status": "no_granules" if payload["hits"] == 0 else "catalog_only"})
    return report("viirs", records)


def modis_inventory():
    base = "https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/61/MCDWD_L3"

    def find(day):
        listing = f"{base}/{day:%Y}/{day:%j}.csv"
        record = {"archive_listing": listing, "day": day.isoformat(), "tile": TILE,
                  "collection": "061"}
        try:
            with session() as client:
                response = client.get(listing, timeout=TIMEOUT)
                if response.status_code == 404:
                    return [record | {"status": "not_listed"}]
                response.raise_for_status()
            rows = csv.DictReader(response.text.splitlines())
            if not {"name", "size", "downloadsLink"}.issubset(rows.fieldnames or []):
                raise ValueError("Unexpected LAADS directory listing")
            matches = [row for row in rows if f".{TILE}." in row["name"] and
                       row["name"].endswith(".hdf")]
            return [record | {"source": row["downloadsLink"], "source_bytes": int(row["size"]),
                              "source_modified": row["last_modified"]}
                    for row in matches] or [record | {"status": "not_listed"}]
        except (requests.RequestException, ValueError, KeyError) as error:
            return [record | {"status": "error", "detail": str(error)}]

    inventory = RAW / "modis" / "inventory.json"
    cached = json.loads(inventory.read_text(encoding="utf-8")) if inventory.exists() else []
    by_day = {row["day"]: [] for row in cached}
    for row in cached:
        by_day[row["day"]].append(row)
    outstanding = [day for day in DAYS if not by_day.get(day.isoformat()) or
                   any(row.get("status") == "error" for row in by_day[day.isoformat()])]
    with ThreadPoolExecutor(max_workers=4) as workers:
        for day, rows in zip(outstanding, workers.map(find, outstanding), strict=True):
            by_day[day.isoformat()] = rows
            write_json(inventory, [row for entries in by_day.values() for row in entries])
    return [row for day in DAYS for row in by_day[day.isoformat()]]


def nasa(source, token):
    inventory, signature = {
        "modis": (modis_inventory, bytes.fromhex("0e031301")),
        "nasadem": (nasadem_inventory, b"PK\x03\x04"),
    }[source]
    records = []
    with session() as client:
        if token:
            client.headers["Authorization"] = f"Bearer {token}"
        trusted_host = {"modis": "ladsweb.modaps.eosdis.nasa.gov",
                        "nasadem": "data.lpdaac.earthdatacloud.nasa.gov"}[source]
        auth_error = None if token else "NASA Earthdata token needed"
        for item in inventory():
            if "status" in item:
                records.append(item)
                continue
            url = item["source"]
            parsed = urlsplit(url)
            if parsed.scheme != "https" or parsed.hostname != trusted_host:
                records.append(item | {"status": "error", "detail": "Unexpected NASA download host"})
                continue
            path = RAW / source / url.rsplit("/", 1)[-1]
            if auth_error and not path.exists():
                records.append(item | {"status": "requires_auth", "detail": auth_error})
                continue
            try:
                records.append(item | download_asset(url, path, client=client,
                               size=item.get("source_bytes"), signature=signature)
                               | {"status": "downloaded"})
            except PermissionError as error:
                auth_error = str(error)
                records.append(item | {"status": "requires_auth", "detail": auth_error})
            except (requests.RequestException, OSError, ValueError) as error:
                records.append(item | {"status": "error", "detail": str(error)})
            if len(records) % 10 == 0:
                report(source, records)
    return report(source, records)


def main():
    jobs = {"weather": weather, "ird": ird, "viirs": viirs,
            "modis": None, "nasadem": None}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", metavar="SOURCE", nargs="+", choices=jobs,
                        help=", ".join(jobs))
    parser.add_argument("--earthdata-token-file", type=Path,
                        help="Read the Earthdata token from a private file")
    args = parser.parse_args()
    token = (args.earthdata_token_file.read_text(encoding="utf-8").strip()
             if args.earthdata_token_file else os.getenv("EARTHDATA_TOKEN"))
    failed = False
    for source in dict.fromkeys(args.sources):
        try:
            job = jobs[source]
            failed |= job() if job else nasa(source, token)
        except (requests.RequestException, OSError, ValueError, KeyError) as error:
            failed |= report(source, [{"status": "error", "detail": str(error)}])
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
