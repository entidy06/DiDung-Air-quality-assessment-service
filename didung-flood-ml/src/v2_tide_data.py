"""Read verified station peaks and keep each season in a separate directory."""
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
import re
import subprocess
import unicodedata

import numpy as np
import pandas as pd

from hcm_old_tide import read_bulletin, tide_time
from tide_clean import ICT, KEY, ORDER, ROOT, STATIONS, snapshot, write_json
from tide_eda import grades
from tide_features import FEATURES
from v2_tide_archive import YEARS, inventory

RIVERS = {"phu_an": ("Phú An", "Sài Gòn"), "nha_be": ("Nhà Bè", "Đồng Điền")}
DAY = timedelta(days=1)


def layout(path, day):
    text = unicodedata.normalize("NFC", subprocess.check_output(
        ["pdftotext", "-layout", path, "-"], text=True))
    sections = re.split(r"MỰC\s+NƯỚC\s+DỰ\s+BÁO", text)
    if len(sections) != 2 or not re.search(r"SỐ\s+LIỆU\s+THỰC\s+ĐO", sections[0]):
        raise ValueError("Không xác minh được hai bảng")
    for section in sections:
        if not re.search(r"Đỉnh\s+triều\s+Chân\s+triều", section, re.I):
            raise ValueError("Không xác minh được thứ tự đỉnh và chân")
    for level, value in zip(("I", "II", "III"), ("40", "50", "60")):
        if not re.search(rf"BĐ\s*{level}\s*:\s*1[.,]{value}\s*m", text):
            raise ValueError(f"Không xác minh được ngưỡng {level}")
    marker = re.search(r"Mực\s+nước\s+(thực\s+đo\s+)?ngày\s+(\d+/\d+/\d+)", sections[0], re.I)
    if not marker or datetime.strptime(marker[2], "%d/%m/%Y").date() != day - DAY:
        raise ValueError("Sai ngày thực đo")
    observed = sections[0][marker.end():]
    header = next((s for s in observed.splitlines() if re.search(r"Mực\s+nước.*giờ", s, re.I)), "")
    centers = [(m.start() + m.end()) / 2 for m in re.finditer(
        r"Mực\s+nước|giờ\s+x\.\s*hiện", header, re.I)]
    if len(centers) != 8:
        raise ValueError("Không đủ cột thực đo")
    lines = {}
    for station, (name, river) in RIVERS.items():
        hits = list(re.finditer(rf"^[ \t]*{name}[ \t]+{river}[ \t]+(.+)$", observed, re.M))
        if len(hits) != 1:
            raise ValueError(f"Sai tên trạm hoặc sông {name}")
        lines[station] = hits[0]
    return "explicit" if marker[1] else "legacy", centers, lines


def measured(centers, line):
    cells = {}
    for token in re.finditer(r"\S+", line[1]):
        pos = line.start(1) - line.start() + (token.start() + token.end()) / 2
        col = min(range(8), key=lambda i: abs(centers[i] - pos))
        if col in cells:
            raise ValueError("Cột quan trắc mơ hồ")
        cells[col] = token[0]
    return [cells.get(i, "") for i in range(4)]


def peaks(tokens, nominal, issued, url):
    for height, clock in zip(tokens[:4:2], tokens[1:4:2], strict=True):
        at = tide_time(pd.Timestamp(nominal), clock, ICT)
        if pd.isna(at) or not re.fullmatch(r"-?\d+(?:[.,]\d{1,2})?", height):
            continue
        yield dict(at=at, level=float(height.replace(",", ".")), issued=issued,
                   source=url, nominal=str(nominal))


def extract(year, out, *, layout_only=False):
    """The layout pass never decodes observed water levels."""
    forecasts, observations, sources = defaultdict(list), defaultdict(list), []
    for record in inventory(year).to_dict("records"):
        sources.append(record)
        record.update(layout="", issued="", error="")
        if not record["file"]:
            record["error"] = "missing_pdf"
            continue
        day = date.fromisoformat(record["day"])
        path = ROOT / record["file"]
        try:
            kind, centers, lines = layout(path, day)
            record["layout"] = kind
            issued, block = read_bulletin(path, record["day"])
            record["issued"] = issued.isoformat()
            if {s for s, _, _ in block} != set(STATIONS) or len(block) != 10:
                raise ValueError("Thiếu khối dự báo")
            if layout_only:
                continue
            measurements = {s: measured(centers, line) for s, line in lines.items()}
            for station, tokens in measurements.items():
                for p in peaks(tokens, day - DAY, issued, record["url"]):
                    observations[station, p["at"].date()].append(p)
            for station, dt, tokens in block:
                if dt.date() not in (day, day + DAY):
                    continue
                if len(tokens) != 8:
                    record["error"] += f" {station} {dt.date()} thiếu cột dự báo"
                    continue
                for p in peaks(tokens, dt.date(), issued, record["url"]):
                    forecasts[station, p["at"].date()].append(p)
        except (ValueError, subprocess.CalledProcessError) as exc:
            record["error"] = str(exc)
    pd.DataFrame(sources).to_csv(out / "sources.csv", index=False)
    return forecasts, observations


def prepare(year, out):
    out.mkdir()
    forecast, observed = extract(year, out)
    log, pairs, counters = [], [], {"forecast": Counter(), "observed": Counter()}
    for day in pd.date_range(f"{year}-09-01", f"{year}-11-30").date:
        decision = datetime.combine(day - DAY, time(12), ICT)
        for station in STATIONS:
            key = station, day
            reasons = set()
            f = snapshot(forecast[key], decision, "forecast", reasons, counters["forecast"])
            o = snapshot(observed[key], decision, "observed", reasons, counters["observed"])
            if len(f) != 2 or len(o) != 2:
                reasons.add("peak_count")
            info = dict(station_id=station, target_date=str(day), split=YEARS[year])
            log.append(dict(info, month=day.month, forecast_peaks=len(f), observed_peaks=len(o),
                            status=next((s for s in ORDER if s in reasons), "kept"),
                            reasons="|".join(sorted(reasons))))
            if reasons:
                continue
            pairs.append(dict(info, decision_at=decision, forecast_issued_at=f[0]["issued"],
                              forecast_source=f[0]["source"], forecast_peak_m=f[0]["level"],
                              forecast_peak_at=f[0]["at"], forecast_second_m=f[1]["level"],
                              forecast_second_at=f[1]["at"], forecast_nominal_date=f[0]["nominal"],
                              forecast_second_nominal_date=f[1]["nominal"],
                              observed_peak_m=o[0]["level"], observed_peak_at=o[0]["at"],
                              observed_source=o[0]["source"], label_available_at=o[0]["issued"]))
    audit, frame = pd.DataFrame(log), pd.DataFrame(pairs)
    audit.to_csv(out / "key_audit.csv", index=False)
    audit.groupby(["station_id", "month", "status"]).size().reset_index(name="n").to_csv(
        out / "quality_by_month.csv", index=False)
    write_json(out / "quality.json", dict(year=year, keys=len(log), kept=len(frame),
                                         status=dict(Counter(audit.status)), counts=counters))
    if (len(log) != 182 or frame.empty or audit.duplicated(KEY).any() or frame.duplicated(KEY).any()
            or len(frame) != (audit.status == "kept").sum() or set(frame.station_id) != set(STATIONS)):
        raise ValueError(f"Thiếu trạm hoặc sai số khóa {year}")
    if (frame.forecast_issued_at > frame.decision_at).any():
        raise ValueError("Bản tin quá hạn")
    if year < 2026 and (frame.label_available_at > pd.Timestamp(year+1, 8, 31, 12, tz=ICT)).any():
        raise ValueError("Nhãn chưa có trước giai đoạn tiếp theo")
    frame.to_parquet(out / "daily_pairs.parquet", index=False)
    frame[KEY + ["split", "decision_at", "label_available_at"]].to_csv(out / "splits.csv", index=False)
    frame["station_code"] = frame.station_id.map(STATIONS)
    frame["forecast_peak_gap_m"] = frame.forecast_peak_m - frame.forecast_second_m
    frame["residual_m"] = frame.observed_peak_m - frame.forecast_peak_m
    frame[KEY + FEATURES].to_parquet(out / "X.parquet", index=False)
    frame[KEY + ["observed_peak_m", "residual_m", "label_available_at"]].to_parquet(
        out / "targets.parquet", index=False)
    describe(frame, year, out)
    return frame


def describe(frame, year, out):
    data = frame.assign(grade=grades(frame.observed_peak_m),
                        month=frame.target_date.str[5:7], error_cm=frame.residual_m * 100)
    data.groupby(["station_id", "month", "grade"]).agg(
        n=("grade", "size"), bias_cm=("error_cm", "mean"),
        mae_cm=("error_cm", lambda x: x.abs().mean())).reset_index().to_csv(
            out / "grades_by_month.csv", index=False)
    calendar = pd.date_range(f"{year}-09-01", f"{year}-11-30").strftime("%Y-%m-%d")
    coverage = data.groupby("target_date").grade.agg(["size", "max"]).reindex(calendar)
    coverage["size"] = coverage["size"].fillna(0).astype(int)
    high = coverage["max"].eq(3)
    starts = high & ~high.shift(fill_value=False)
    coverage["event_III"] = starts.cumsum().where(high)
    coverage.to_csv(out / "coverage.csv", index_label="target_date")
    report = dict(n=len(data), days=data.target_date.nunique(),
                  grades=np.bincount(data.grade, minlength=4).tolist(),
                  high_days=int(high.sum()), runs_III=int(starts.sum()),
                  missing_days=coverage.index[coverage["size"] == 0].tolist(),
                  partial_days=coverage.index[coverage["size"] == 1].tolist())
    write_json(out / "eda.json", report)
    print(year, report["n"], "grades", report["grades"], "runs III", report["runs_III"])
