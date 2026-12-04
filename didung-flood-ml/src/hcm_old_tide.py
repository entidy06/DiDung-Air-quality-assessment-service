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
    "station_id", "local_date", "tide_forecast_peak_m", "issued_at_local", "source_ref",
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


def parse_bulletin(path: Path, expected_date, source_url):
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
        r"^\s*(?:(Phú\s+An|Nhà\s+Bè|Thủ\s+Dầu\s+Một)\s+)?"
        r"(\d{2}/\d{2})\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)"
    )
    rows = [match.groups() for line in table.splitlines() if (match := pattern.match(line))]
    forecasts = []
    for start in range(0, len(rows), len(days)):
        block = rows[start:start + len(days)]
        names = {" ".join(row[0].split()) for row in block if row[0]}
        if len(names) != 1 or [row[1] for row in block] != expected:
            raise ValueError("Cannot verify station and consecutive dates for forecast block")
        station = STATION_NAMES.get(names.pop())
        if station is None:
            continue
        for date, (_, _, first, first_hour, second, second_hour) in zip(days, block, strict=True):
            if not all(re.fullmatch(r"-?\d+[.,]\d{1,2}", h) for h in (first, second)):
                continue
            if not all(re.fullmatch(r"(?:[01]?\d|2[0-3])[.:][0-5]\d|24[.:]00", h)
                       for h in (first_hour, second_hour)):
                continue
            peak = max(float(first.replace(",", ".")), float(second.replace(",", ".")))
            forecasts.append((station, date, peak, issued, source_url))
    if {row[0] for row in forecasts} != set(STATIONS):
        raise ValueError("Missing usable forecast rows for Phú An or Nhà Bè")
    return pd.DataFrame(forecasts, columns=FORECAST_COLUMNS)


if __name__ == "__main__":
    download()
