"""Create reviewed flood inputs. No Cloud writes or automatic publication."""
import argparse
import json
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

from hcm_old_tide import read_bulletin
from tide_clean import ROOT, digest
from v2_tide_data import layout, peaks

OUT = ROOT / "reports/flood-watch-v4"
REPORT = ROOT.parent / "docs/reports"
IFS = "https://single-runs-api.open-meteo.com/v1/forecast"
ZONE = "ifs:10.72056:106.69611"
LAT, LON = 10.720562, 106.69611
CSGT = "https://congan.hochiminhcity.gov.vn/wps/portal/Home/trang-chu/noi-dung-chi-tiet/tin-chuyen-nganh/tin%2Bhoat%2Bdong/phong%2Bcsgt%2Bcanh%2Bbao%2B122%2Bdiem%2Bngap%2Bnuoc%2Btren%2Bdia%2Bban%2Btphcm?WCM_Page.CATP_Menu_TinTucChiTiet_Related=1"


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n")


def archive(start, end, cycles):
    """Cache one run per day and cycle. The JS importer checks all hourly keys and units."""
    errors = []
    with requests.Session() as client:
        for target in pd.date_range(start, end):
            for cycle in cycles:
                run = f"{target - timedelta(days=1):%Y-%m-%d}T{cycle}:00"
                path = OUT / "ifs" / f"{target:%Y-%m-%d}-{cycle}.json"
                if path.exists():
                    continue
                try:
                    params = dict(latitude=LAT, longitude=LON, models="ecmwf_ifs", hourly="precipitation",
                                  timezone="UTC", forecast_days=3, cell_selection="nearest", run=run)
                    response = client.get(IFS, params=params, timeout=20)
                    response.raise_for_status()
                    raw = response.json()
                    if raw["hourly"]["time"][0] != run:
                        raise ValueError("Unexpected run")
                    save(path, dict(run=run, response=raw, zone=ZONE))
                except (ValueError, KeyError, requests.RequestException) as exc:
                    errors.append((run, str(exc)))
                    if "429" in str(exc) or len(errors) >= 8:
                        raise
                time.sleep(0.4)
    print("Missing IFS", errors)


def bulletin(path, day, url):
    if not url.startswith("https://www.phongchonglutbaotphcm.gov.vn/") and not url.startswith(
            "https://phongchonglutbaotphcm.gov.vn/"):
        raise ValueError("Unrecognized bulletin source")
    layout(path, day)
    issued, rows = read_bulletin(path, day.isoformat())
    output = []
    for station in ("phu_an", "nha_be"):
        entries = [(d, tokens) for s, d, tokens in rows if s == station]
        if len(entries) != 5:
            raise ValueError(f"Missing block for {station}")
        found, incomplete = [], []
        for d, tokens in entries:
            if len(tokens) != 8:
                incomplete.append(str(d.date()))
                continue
            items = list(peaks(tokens, d.date(), issued, url))
            if len(items) != 2 or items[0]["at"] == items[1]["at"]:
                incomplete.append(str(d.date()))
            for item in items:
                found.append(dict(at=item["at"].isoformat(), level=item["level"]))
        start = issued.normalize()
        output.append(dict(kind="bulletin", source_key=station, issued_at=issued.isoformat(),
                           valid_from=start.isoformat(), valid_to=(start + timedelta(days=5)).isoformat(),
                           source_url=url, sha256=digest(path),
                           payload=dict(peaks=found, incomplete=incomplete, limits=[1.4, 1.5, 1.6])))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    weather = sub.add_parser("archive")
    weather.add_argument("start", type=date.fromisoformat)
    weather.add_argument("end", type=date.fromisoformat)
    weather.add_argument("--cycles", nargs="+", choices=["00", "06"], default=["00", "06"])
    pdf = sub.add_parser("bulletin")
    pdf.add_argument("file", type=Path)
    pdf.add_argument("date", type=date.fromisoformat)
    pdf.add_argument("url")
    pdf.add_argument("--stdout", action="store_true", help="Read only, leave the live import queue untouched")
    sub.add_parser("prepare")
    args = parser.parse_args()
    if args.action == "archive":
        archive(args.start, args.end, args.cycles)
    elif args.action == "bulletin":
        rows = bulletin(args.file, args.date, args.url)
        if args.stdout:
            print(json.dumps(rows, allow_nan=False))
        else:
            save(OUT / "bulletin.json", rows)
    else:
        from flood_catalog import prepare
        prepare()
