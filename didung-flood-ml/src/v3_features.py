"""As-of joins for the two stations. Dates are calendar dates in Vietnam."""
from collections import defaultdict
from datetime import date, datetime, time
from math import cos, pi, sin
import re
import subprocess
import unicodedata

import numpy as np
import pandas as pd

from hcm_old_tide import read_bulletin
from tide_clean import ICT, STATIONS
from tide_features import FEATURES
from v2_tide_data import DAY, peaks

GROUPS = {
    "A": ["residual_lag2_m", "residual_mean3_m"],
    "B": ["forecast_change_m", "forecast_revision_m"],
    "C": ["rain_nha_be_24h_mm", "rain_nha_be_72h_mm"],
    "D": ["fortnight_sin", "fortnight_cos"],
}
OPTIONAL = GROUPS["A"] + GROUPS["B"] + GROUPS["C"]
EPOCH = date(2000, 1, 1)
PERIOD = 14.765


def columns(config):
    if config == "raw":
        return []
    extra = [] if config == "V2" else [c for g in config for c in GROUPS[g]]
    return FEATURES + extra + [c + "_missing" for c in extra if c in OPTIONAL]


def noon(day):
    return datetime.combine(day, time(12), ICT)


def rain(path, issue):
    text = unicodedata.normalize("NFC", subprocess.check_output(
        ["pdftotext", "-layout", path, "-"], text=True))
    end = issue.date()
    # In 2026 Poppler interleaves reservoir headings between the two dates.
    header = text.split("Sr.P.Miêng")[0]
    interval = re.search(r"từ\s+7h\s+(\d+/\d+).*?đến.*?7h\s+(\d+/\d+)", header, re.I | re.S)
    tokens = re.findall(r"^[ \t]*Nhà Bè[ \t]+(.*?)Sr\.P\.Miêng", text, re.M)
    token = tokens[0].strip() if len(tokens) == 1 else ""
    if not re.search(r"Lượng\s+mưa\s*\(mm\)", text, re.I) or not interval or (
            interval.groups() != ((end - DAY).strftime("%d/%m"), end.strftime("%d/%m"))):
        return token, None, "unverified_interval"
    if issue < datetime.combine(end, time(7), ICT):
        return token, None, "unclosed_interval"
    if token == "-" and re.search(r"\(\s*-\s*\)\s*:\s*không mưa", text, re.I):
        return token, 0.0, ""
    if re.fullmatch(r"\d+(?:[.,]\d+)?", token):
        return token, float(token.replace(",", ".")), ""
    return token, None, "unknown_rain"


class Calendar:
    def __init__(self):
        self.editions = {}
        self.history = {}
        self.audit = []

    def add(self, day, path, url):
        if day in self.editions or not url:
            raise ValueError(f"Duplicate/unknown source on {day}")
        issue, block = read_bulletin(path, str(day))
        token, amount, reason = rain(path, issue)
        values = defaultdict(list)
        for station, target, tokens in block:
            if len(tokens) != 8:
                continue
            for peak in peaks(tokens, target.date(), issue, url):
                actual = peak["at"].date()
                if actual <= day + 2 * DAY:
                    values[station, actual].append(peak)
        self.editions[day] = (issue, url, values, amount, reason)
        return dict(day=str(day), source=url, issued=issue, rain_token=token, rain_mm=amount,
                    start=datetime.combine(day - DAY, time(7), ICT),
                    end=datetime.combine(day, time(7), ICT), rain_reason=reason)

    def forecast(self, station, target, issue_day):
        if issue_day not in self.editions:
            return None
        issue, url, values, _, _ = self.editions[issue_day]
        if issue > noon(issue_day):
            return None
        items = values.get((station, target), [])
        distinct = {(p["at"], p["level"]) for p in items}
        if len(distinct) != 2 or len({t for t, h in distinct}) != 2:
            return None
        first, second = sorted((h for t, h in distinct), reverse=True)
        return first, second, issue, url

    def observe(self, station, target, observed, published, source):
        forecast = self.forecast(station, target, target - DAY)
        if forecast is None:
            return
        if published.date() != target + DAY or not source:
            raise ValueError("Unknown observation time or source")
        self.history[station, target] = (observed - forecast[0], published, source)

    def row(self, station, day):
        issue_day = day - DAY
        cutoff = noon(issue_day)
        f = self.forecast(station, day, issue_day)
        if f is None:
            return None
        base, second, issue, url = f
        row = dict(station_id=station, target_date=str(day), decision_at=cutoff,
                   forecast_issued_at=issue, forecast_peak_m=base,
                   forecast_peak_gap_m=base-second, station_code=STATIONS[station])

        def save(col, value, sources, reason="", unit="m"):
            latest = max((dt for dt, _ in sources), default=None)
            if latest and latest > cutoff:
                raise ValueError(f"Future input {col} for {day}")
            if value is None and not reason:
                raise ValueError(f"Unexplained missing {col}")
            row[col] = np.nan if value is None else value
            if col in OPTIONAL:
                row[col + "_missing"] = int(value is None)
            self.audit.append(dict(station_id=station, target_date=str(day), feature=col,
                                   value=value, unit=unit, cutoff=cutoff, available=latest,
                                   source_keys="|".join(s for _, s in sources), reason=reason))

        origin = [(issue, f"{issue_day}/{station}/{day}")]
        save(FEATURES[0], base, origin)
        save(FEATURES[1], STATIONS[station], [], unit="code")
        save(FEATURES[2], base-second, origin)
        for col, count in zip(GROUPS["A"], (1, 3)):
            values, sources, missing = [], [], []
            for lag in range(2, 2 + count):
                t = day - lag * DAY
                prior = self.history.get((station, t))
                if not prior or prior[1] > cutoff:
                    missing.append(f"unavailable:{t}")
                    continue
                values.append(prior[0])
                sources.extend([(prior[1], f"{t+DAY}/{station}/observed/{t}"),
                                (self.editions[t-DAY][0], f"{t-DAY}/{station}/{t}")])
            save(col, None if missing else sum(values)/count, sources, "|".join(missing))

        for col, target, published in [(GROUPS["B"][0], issue_day, issue_day),
                                       (GROUPS["B"][1], day, day - 2*DAY)]:
            other = self.forecast(station, target, published)
            if other:
                save(col, base - other[0], origin + [(other[2], f"{published}/{station}/{target}")])
            else:
                save(col, None, origin, f"missing_pair:{published}/{target}")
        for col, count in zip(GROUPS["C"], (1, 3)):
            total, sources, missing = 0.0, [], []
            for k in range(count):
                end = issue_day - k * DAY
                edition = self.editions.get(end)
                if not edition or edition[0] > cutoff:
                    missing.append(f"unavailable:{end}")
                elif edition[3] is None:
                    missing.append(f"{edition[4]}:{end}")
                else:
                    total += edition[3]
                    sources.append((edition[0], f"{end}/nha_be/rain"))
            save(col, None if missing else total, sources, "|".join(missing), "mm")
        angle = 2*pi*(day-EPOCH).days/PERIOD
        save(GROUPS["D"][0], sin(angle), [], unit="unitless")
        save(GROUPS["D"][1], cos(angle), [], unit="unitless")
        return row
