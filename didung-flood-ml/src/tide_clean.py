"""Create an auditable daily panel from the two local tide snapshots."""

from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
INPUTS = {
    "forecast": ROOT / "data/processed/hcm_old_3h_v3/tide_station_3h.parquet",
    "observed": ROOT / "data/processed/thanh_da_pilot_v2/station_tide_extrema.parquet",
}
SNAPSHOT = {
    "forecast": "2699062d90abfb67586e3cc0951b83be4049a116017c2a229e8998c5e52f24fc",
    "observed": "8849092c95cac68b40af559e906cb7bef8d86a8ef67d3fe67938f9da0533c026",
}
ICT = ZoneInfo("Asia/Ho_Chi_Minh")
STATIONS = {"phu_an": 0, "nha_be": 1}
START, END = date(2025, 9, 1), date(2025, 11, 30)
KEY = ["station_id", "target_date"]
ORDER = ["conflict", "invalid", "no_d1_forecast", "no_observation", "peak_count"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8")


def local(value):
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError(f"Thiếu giờ có múi giờ tại nguồn: {value!r}")
    return value.astimezone(ICT)


def read_peaks(kind, path, counts):
    table = pq.read_table(path)
    counts["input_rows"] = table.num_rows
    groups = defaultdict(list)
    for row in table.to_pylist():
        station = row["station_id"]
        forecast = kind == "forecast"
        items = (row["tide_extrema"] or []) if forecast else [row]
        for item in items:
            if item["extreme"] != "peak":
                counts["non_peak"] += 1
                continue
            at = local(item["at_local" if forecast else "observed_at_local"])
            if station not in STATIONS or not START <= at.date() <= END:
                counts["outside_scope"] += 1
                continue
            if forecast and row["local_date"] != at.date():
                raise ValueError(f"Ngày khung không khớp cực trị tại {station} {at}")
            groups[station, at.date()].append({
                "at": at, "issued": local(item["issued_at_local"]), "level": item["level_m"],
                "source": item["source_ref"], "nominal": item.get("nominal_date"),
            })
            counts["in_period_peaks"] += 1
    return groups


def snapshot(rows, decision, kind, reasons, counts):
    """Keep one bulletin, never backfill a missing peak from another edition."""
    if kind == "forecast":
        valid = [p for p in rows if p["issued"].date() == decision.date()
                 and p["issued"] <= decision]
        counts["outside_issue_window"] += len(rows) - len(valid)
    else:
        valid = [p for p in rows if p["issued"].date() > p["at"].date()]
        if len(valid) != len(rows):
            reasons.add("invalid")
    if not valid:
        reasons.add("no_d1_forecast" if kind == "forecast" else "no_observation")
        return []
    latest = max(p["issued"] for p in valid)
    current = [p for p in valid if p["issued"] == latest]
    counts["older_editions"] += len(valid) - len(current)
    if len({p["source"] for p in current}) != 1:
        reasons.add("conflict")
    unique = {}
    for p in current:
        if not p["source"] or p["level"] is None or not isfinite(p["level"]):
            reasons.add("invalid")
            continue
        if p["at"] in unique:
            if unique[p["at"]] != p:
                reasons.add("conflict")
            else:
                counts["duplicates"] += 1
        unique[p["at"]] = p
    return sorted(unique.values(), key=lambda p: (-p["level"], p["at"]))


def clean(out):
    out.mkdir()
    hashes = {k: digest(p) for k, p in INPUTS.items()}
    counts = {k: Counter() for k in INPUTS}
    forecasts, observed = [read_peaks(k, path, counts[k]) for k, path in INPUTS.items()]
    audit, pairs = [], []
    for day in pd.date_range(START, END).date:
        decision = datetime.combine(day - timedelta(days=1), time(12), ICT)
        for station in STATIONS:
            key = station, day
            reasons = set()
            f = snapshot(forecasts[key], decision, "forecast", reasons, counts["forecast"])
            o = snapshot(observed[key], decision, "observed", reasons, counts["observed"])
            if len(f) != 2 or len(o) != 2:
                reasons.add("peak_count")
            state = next((x for x in ORDER if x in reasons), "kept")
            info = {"station_id": station, "target_date": day.isoformat()}
            audit.append(dict(info, month=day.month, forecast_peaks=len(f), observed_peaks=len(o),
                              status=state, reasons="|".join(sorted(reasons)),
                              forecast_issues="|".join(sorted({p["issued"].isoformat() for p in forecasts[key]})),
                              observed_issues="|".join(sorted({p["issued"].isoformat() for p in observed[key]}))))
            if reasons:
                continue
            pairs.append(dict(
                info, decision_at=decision, forecast_issued_at=f[0]["issued"],
                forecast_source=f[0]["source"], forecast_peak_m=f[0]["level"],
                forecast_peak_at=f[0]["at"], forecast_second_m=f[1]["level"],
                forecast_second_at=f[1]["at"], forecast_nominal_date=f[0]["nominal"],
                forecast_second_nominal_date=f[1]["nominal"], observed_peak_m=o[0]["level"],
                observed_peak_at=o[0]["at"], observed_source=o[0]["source"],
                label_available_at=o[0]["issued"],
            ))
    log = pd.DataFrame(audit)
    frame = pd.DataFrame(pairs)
    if len(log) != 182 or log.duplicated(KEY).any() or len(frame) != (log.status == "kept").sum():
        raise ValueError("Sổ khóa không cân bằng")
    log.to_csv(out / "key_audit.csv", index=False)
    report = {
        "sha256": hashes, "same_as_spec_snapshot": hashes == SNAPSHOT,
        "input_counts": counts, "keys": len(log), "kept": len(frame),
        "excluded": len(log) - len(frame), "status": dict(Counter(log.status)),
        "by_station_month": log.groupby(["station_id", "month", "status"]).size()
        .reset_index(name="n").to_dict("records"),
        "availability_assumption": "Giờ phát in trên bản tin được coi là giờ khả dụng.",
    }
    write_json(out / "quality.json", report)
    if frame.empty or frame.duplicated(KEY).any():
        raise ValueError("Tập ghép rỗng hoặc trùng khóa")
    frame.to_parquet(out / "daily_pairs.parquet", index=False)
    return frame, log
