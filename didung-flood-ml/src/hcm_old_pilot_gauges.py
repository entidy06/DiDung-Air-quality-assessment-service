"""Extract timestamped observations from the measured section of official HCMC bulletins."""

import re
import subprocess
import unicodedata
from urllib.parse import quote

import pandas as pd

from hcm_old_tide import ARCHIVE, read_bulletin, tide_time
from preprocess_data import DAYS, LOCAL_TZ

RAIN_STATIONS = {"Mạc Đĩnh Chi": "mac_dinh_chi", "Tân Sơn Hòa": "tan_son_hoa", "Nhà Bè": "nha_be"}
TIDE_STATIONS = {"Phú An": "phu_an", "Nhà Bè": "nha_be"}


def extract_gauges(directory):
    rain, tide, issues, files = [], [], [], []
    for issued_day in pd.date_range(DAYS[0] - pd.Timedelta(days=1), DAYS[-1] + pd.Timedelta(days=1)):
        names = [f"HCMC_TVHN_{issued_day:%Y%m%d}{suffix}.pdf" for suffix in ("", " (1)")]
        names.extend([f"Ban tin ngay {issued_day:%d-%m-%Y}.pdf",
                      f"Bản tin ngày {issued_day.day}-{issued_day:%m-%Y}.pdf"])
        path = next((directory / n for n in names if (directory / n).is_file()), None)
        if path is None:
            issues.append({"date": str(issued_day.date()), "issue": "missing_bulletin"})
            continue
        files.append(path)
        url = f"{ARCHIVE}/{issued_day:%Y/%m-%Y}/{quote(path.name)}"
        try:
            issued, _ = read_bulletin(path, issued_day.date().isoformat())
            raw = subprocess.check_output(["pdftotext", "-layout", path, "-"], text=True)
            text = unicodedata.normalize("NFC", raw)
            measured = re.split(r"MỰC\s+NƯỚC\s+DỰ\s+BÁO", text)[0]
            marker = re.search(r"MỰC\s+NƯỚC\s+THỰC\s+ĐO\s+NGÀY\s+(\d+/\d+/\d+)", measured, re.I)
            if marker is None:
                raise ValueError("missing measured table or date")
            day = pd.to_datetime(marker[1], format="%d/%m/%Y")
            if day != issued_day - pd.Timedelta(days=1):
                raise ValueError("reported tide date differs from previous day")
            meta = {"issued_at_local": issued, "source_ref": url}
            rainfall = rain_rows(measured[:marker.start()], day, issued_day, text, meta)
            extrema = tide_rows(measured[marker.end():], day, meta)
            rain.extend(rainfall)
            tide.extend(extrema)
        except ValueError as error:
            issues.append({"date": str(issued_day.date()), "issue": str(error)})
    return pd.DataFrame(rain), pd.DataFrame(tide), issues, files


def rain_rows(section, day, issued_day, text, meta):
    start, end = (d.tz_localize(LOCAL_TZ) + pd.Timedelta(hours=7) for d in (day, issued_day))
    dates = re.search(r"từ\s+7h\s+(\d+/\d+)\s+đến.*?7h\s+(\d+/\d+)", section, re.I | re.S)
    if not dates or list(dates.groups()) != [d.strftime("%d/%m") for d in (day, issued_day)]:
        raise ValueError("unverified rain observation interval")
    rows = []
    for name, station in RAIN_STATIONS.items():
        # Rainfall shares printed rows with a separate reservoir table.
        reservoir = {"Mạc Đĩnh Chi": "Trị An", "Tân Sơn Hòa": "Thác Mơ", "Nhà Bè": "Sr.P.Miêng"}[name]
        line = re.search(r"^[ \t]*" + re.escape(name) + r"[ \t]+(.*?)" + re.escape(reservoir),
                         section, re.M)
        token = line[1].strip() if line else None
        value = None
        if token == "-" and re.search(r"\(\s*-\s*\)\s*:\s*không mưa", text, re.I):
            value = 0.0
        elif token and re.fullmatch(r"\d+(?:[.,]\d+)?", token):
            value = float(token.replace(",", "."))
        rows.append(dict(meta, station_id=station, start_local=start, end_local=end, rain_mm=value, raw_token=token))
    return rows


def tide_rows(section, day, meta):
    header = next((l for l in section.splitlines() if re.search(r"Mực\s+nước.*giờ", l, re.I)), "")
    centres = [(m.start() + m.end()) / 2 for m in re.finditer(r"Mực\s+nước|giờ\s+x\.\s*hiện", header, re.I)]
    if len(centres) != 8:
        raise ValueError("unverified observed tide table columns")
    rows = []
    for name, station in TIDE_STATIONS.items():
        line = re.search(r"^[ \t]*" + name + r"[ \t]+(?:Sài Gòn|Đồng Điền)[ \t]+(.*)$", section, re.M)
        if not line:
            raise ValueError(f"missing observed tide row for {name}")
        fields = {}
        for token in re.finditer(r"\S+", line[1]):
            at = line.start(1) - line.start() + (token.start() + token.end()) / 2
            col = min(range(8), key=lambda i: abs(centres[i] - at))
            if col in fields:
                raise ValueError(f"ambiguous column in {name}")
            fields[col] = token[0]
        for i in range(0, 8, 2):
            level = fields.get(i, "")
            clock = fields.get(i + 1, "")
            at = tide_time(day, clock, LOCAL_TZ)
            if pd.notna(at) and re.fullmatch(r"-?\d+(?:[.,]\d+)?", level):
                rows.append(dict(meta, station_id=station, observed_at_local=at,
                                 extreme="peak" if i < 4 else "trough", level_m=float(level.replace(",", "."))))
    return rows
