"""Collect immutable editions for each season, without reading holdout levels."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import quote

import pandas as pd
import requests

from hcm_old_tide import ARCHIVE, DIRECTORY
from tide_clean import ROOT, digest

CACHE = ROOT / "data/raw/tide/v2"
YEARS = {2024: "train", 2025: "validation", 2026: "test"}


def issue_days(year):
    start = date(year, 8, 31)
    return [start + timedelta(days=i) for i in range(93)]


def filenames(day):
    stem = f"HCMC_TVHN_{day:%Y%m%d}"
    return list(dict.fromkeys([
        f"{stem}.pdf", f"{stem} (1).pdf", f"Ban tin ngay {day:%d-%m-%Y}.pdf",
        f"Bản tin ngày {day.day}-{day:%m-%Y}.pdf", f"Bản tin ngày {day:%d-%m-%Y}.pdf",
        f"Ban tin ngay {day.day}-{day:%m-%Y}.pdf",
    ]))


def collect(day):
    folder = CACHE / str(day.year)
    folder.mkdir(exist_ok=True, parents=True)
    prefix = f"{ARCHIVE}/{day:%Y/%m-%Y}/"
    attempts = []
    candidates = [(path, prefix + quote(name)) for name in filenames(day)
                  for path in (folder / name, DIRECTORY / name) if path.is_file()]
    if not candidates:
        for name in filenames(day):
            url = prefix + quote(name)
            try:
                response = requests.get(url, timeout=(8, 25))
                response.raise_for_status()
                if not response.content.startswith(b"%PDF-"):
                    raise ValueError("not PDF")
            except (requests.RequestException, ValueError) as exc:
                attempts.append(f"{name}: {exc}")
                continue
            path = folder / name
            temp = path.with_suffix(".part")
            temp.write_bytes(response.content)
            temp.replace(path)
            candidates.append((path, url))
            break
    if not candidates:
        candidates = [(None, "")]
    return [dict(day=str(day), url=url, file=str(path.relative_to(ROOT)) if path else "",
                 sha256=digest(path) if path else "", attempts=" | ".join(attempts))
            for path, url in candidates]


def download():
    for year in YEARS:
        # Preserve the original retrieval errors and hash on cache-only replays.
        manifest = CACHE / f"{year}.csv"
        if manifest.exists() and inventory(year).file.ne("").all():
            print(year, "verified cached inventory", flush=True)
            continue
        with ThreadPoolExecutor(max_workers=3) as pool:
            records = [r for batch in pool.map(collect, issue_days(year)) for r in batch]
        frame = pd.DataFrame(records)
        frame.to_csv(manifest, index=False)
        print(year, "missing:", frame.loc[frame.file == "", "day"].tolist(), flush=True)


def inventory(year):
    records = pd.read_csv(CACHE / f"{year}.csv", keep_default_na=False)
    if set(records.day) != set(map(str, issue_days(year))):
        raise ValueError(f"Thiếu lịch nguồn {year}")
    for row in records.itertuples():
        if row.file and digest(ROOT / row.file) != row.sha256:
            raise ValueError(f"Bản tin đã thay đổi {row.file}")
    return records


if __name__ == "__main__":
    download()
