"""Cache official five-day bulletins and parse strictly timed tide forecasts."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
import re
import subprocess
import unicodedata

import pandas as pd
import requests

from download_data import DAYS, RAW, TIMEOUT, file_record, report

DIRECTORY = RAW / "tide" / "hcm"
ARCHIVE = "https://www.phongchonglutbaotphcm.gov.vn/phocadownload"
STATIONS = ("phu_an", "nha_be")
STATION_NAMES = {"Phú An": "phu_an", "Nhà Bè": "nha_be"}
FORECAST_COLUMNS = [
    "station_id", "local_date", "tide_forecast_peak_m", "tide_forecast_peak_at_local",
    "issued_at_local", "source_ref",
]


def download():
    DIRECTORY.mkdir(parents=True, exist_ok=True)

    def fetch(day):
        filename = f"HCMC_TVHN_{day:%Y%m%d}.pdf"
        url = f"{ARCHIVE}/{day:%Y}/{day:%m-%Y}/{filename}"
        path = DIRECTORY / filename
        meta = {"day": day.isoformat(), "source": url}
        try:
            if not path.is_file():
                response = requests.get(url, timeout=TIMEOUT)
                response.raise_for_status()
                if not response.content.startswith(b"%PDF-"):
                    raise ValueError("Unexpected response instead of PDF")
                staged = path.with_suffix(".part")
                staged.write_bytes(response.content)
                staged.replace(path)
            return meta | file_record(path) | {"status": "downloaded"}
        except (OSError, ValueError, requests.RequestException) as error:
            return meta | {"status": "error", "detail": str(error)}

    dates = [DAYS[0] - timedelta(days=i) for i in range(4, 0, -1)] + DAYS[:-1]
    with ThreadPoolExecutor(max_workers=3) as workers:
        records = list(workers.map(fetch, dates))
    report("tide_hcm", records, scope={"area": "pre-merger HCMC", "stations": list(STATIONS),
                                      "first_issue_date": dates[0].isoformat(),
                                      "last_issue_date": dates[-1].isoformat()})
    print(f"{sum(record['status'] == 'downloaded' for record in records)}/{len(records)} PDFs cached")


def read_bulletin(path: Path, expected_date):
    result = subprocess.run(
        ["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True
    )
    text = unicodedata.normalize("NFC", result.stdout)
    issue = re.search(
        r"Tin\s+phát\s+lúc\s*:\s*(\d{1,2})[:h.](\d{2})\s+giờ\s+ngày\s+(\d{1,2})"
        r"\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", text, flags=re.IGNORECASE
    )
    if issue is None:
        raise ValueError("Bulletin issue date/time not found")
    hour, minute, day, month, year = map(int, issue.groups())
    issued = pd.Timestamp(year, month, day, hour, minute, tz="Asia/Ho_Chi_Minh")
    if issued.date().isoformat() != expected_date:
        raise ValueError("Issue date differs from archive date")

    days = pd.date_range(issued.date(), periods=5)
    expected = [day.strftime("%d/%m") for day in days]
    table_marker = re.search(r"MỰC\s+NƯỚC\s+DỰ\s+BÁO", text)
    if table_marker is None:
        raise ValueError("Forecast table not found")
    table = re.split(r"Cảnh\s+báo|Ghi\s+chú|Tin\s+phát", text[table_marker.end():])[0]
    pattern = re.compile(
        r"^\s*(?:(Phú\s+An|Nhà\s+Bè|Thủ\s+Dầu\s+Một)\s+)?(\d{2}/\d{2})\s+(\S.*)$"
    )
    rows = [match.groups() for line in table.splitlines() if (match := pattern.match(line))]
    station_days = []
    for start in range(0, len(rows), len(days)):
        block = rows[start:start + len(days)]
        names = {" ".join(row[0].split()) for row in block if row[0]}
        if len(names) != 1 or [row[1] for row in block] != expected:
            raise ValueError("Cannot verify station and consecutive dates for forecast block")
        station = STATION_NAMES.get(names.pop())
        if station is None:
            continue
        station_days.extend(
            (station, date, values.split()) for date, (_, _, values) in zip(days, block, strict=True)
        )
    return issued, station_days


def tide_time(date, time, timezone):
    if not re.fullmatch(r"(?:[01]?\d|2[0-3])[.:][0-5]\d|24[.:]00", time):
        return pd.NaT
    hours, minutes = map(int, re.split(r"[.:]", time))
    return date.tz_localize(timezone) + pd.Timedelta(hours=hours, minutes=minutes)


def parse_bulletin(path: Path, expected_date, source_url):
    issued, station_days = read_bulletin(path, expected_date)
    forecasts = []
    for station, date, values in station_days:
        if len(values) < 4:
            continue
        first, first_hour, second, second_hour = values[:4]
        if not all(re.fullmatch(r"-?\d+[.,]\d{1,2}", level) for level in (first, second)):
            continue
        peak = max(float(level.replace(",", ".")) for level in (first, second))
        times = [tide_time(date, time, issued.tz) for level, time in (
            (first, first_hour), (second, second_hour),
        ) if float(level.replace(",", ".")) == peak]
        peak_at = min((time for time in times if pd.notna(time)), default=pd.NaT)
        forecasts.append((station, date, peak, peak_at, issued, source_url))
    if {row[0] for row in forecasts} != set(STATIONS):
        raise ValueError("Missing usable forecast rows for Phú An or Nhà Bè")
    return pd.DataFrame(forecasts, columns=FORECAST_COLUMNS)


EXTREMA_COLUMNS = [
    "station_id", "nominal_date", "extreme", "at_local", "level_m", "issued_at_local", "source_ref",
]


def parse_bulletin_extrema(path: Path, expected_date, source_url):
    """Keep both published peaks and troughs, including missing pairs."""
    issued, station_days = read_bulletin(path, expected_date)
    if {station for station, _, _ in station_days} != set(STATIONS):
        raise ValueError("Missing forecast block for Phú An or Nhà Bè")
    extrema = []
    for station, date, values in station_days:
        if len(values) != 8:
            raise ValueError(f"Expected four tide pairs for {station} on {date.date()}")
        for kind, level, clock in zip(("peak", "peak", "trough", "trough"), values[::2], values[1::2], strict=True):
            at = tide_time(date, clock, issued.tz)
            level_m = float(level.replace(",", ".")) if re.fullmatch(r"-?\d+[.,]\d{1,2}", level) else None
            extrema.append((station, date, kind, at, level_m, issued, source_url))
    return pd.DataFrame(extrema, columns=EXTREMA_COLUMNS)


if __name__ == "__main__":
    download()
