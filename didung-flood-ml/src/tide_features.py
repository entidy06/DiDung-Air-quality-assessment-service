"""Fixed calendar splits, release-time guards and the three V1 predictors."""

import numpy as np
import pandas as pd

from tide_clean import ICT, KEY, STATIONS, write_json

FEATURES = ["forecast_peak_m", "station_code", "forecast_peak_gap_m"]
VALID_START = pd.Timestamp("2025-09-30 12:00", tz=ICT)
FINAL_START = pd.Timestamp("2025-10-31 12:00", tz=ICT)
TEST_DATE = "2025-11-01"


def plan_splits(pairs, out):
    out.mkdir()
    df = pairs[KEY + ["decision_at", "forecast_issued_at", "label_available_at"]].copy()
    dates = df.target_date
    labels = df.label_available_at
    df["split"] = np.select(
        [dates < "2025-09-30", dates == "2025-09-30", dates < "2025-10-31",
         dates == "2025-10-31"],
        ["train", "gap1", "validation", "gap2"], default="holdout")
    df["reason"] = np.where(df.split.isin(["gap1", "gap2"]), "publication_gap", "")
    late = ((df.split.eq("train") & (labels > VALID_START)) |
            (df.split.eq("validation") & (labels > FINAL_START)))
    df.loc[late, ["split", "reason"]] = ["excluded", "label_published_late"]
    df["refit"] = (dates < "2025-10-31") & (labels <= FINAL_START)
    if not (pairs.forecast_issued_at <= df.decision_at).all():
        raise ValueError("Dự báo đến sau giờ chốt")
    df.to_csv(out / "splits.csv", index=False)
    return df


def build(pairs, out):
    x = pairs[KEY + ["forecast_peak_m"]].copy()
    x["station_code"] = pairs.station_id.map(STATIONS)
    x["forecast_peak_gap_m"] = pairs.forecast_peak_m - pairs.forecast_second_m
    y = pairs[KEY + ["observed_peak_m", "label_available_at"]].copy()
    y["residual_m"] = y.observed_peak_m - x.forecast_peak_m
    if (not np.isfinite(x[FEATURES].to_numpy()).all() or
            not np.isfinite(y.residual_m).all() or (x.forecast_peak_gap_m < 0).any()):
        raise ValueError("Đầu vào hoặc nhãn không hợp lệ")
    x.to_parquet(out / "X.parquet", index=False)
    y.to_parquet(out / "targets.parquet", index=False)
    write_json(out / "schema.json", {
        "version": 1, "features": FEATURES, "station_codes": STATIONS, "height_unit": "m",
        "target": "observed_peak_m - forecast_peak_m", "timezone": str(ICT),
        "decision": "D-1 12:00", "train_cutoff": VALID_START.isoformat(),
        "refit_cutoff": FINAL_START.isoformat(), "holdout_from": TEST_DATE,
        "scale": "train population std, ddof=0; constant columns use 1",
    })


def dataset(out, split):
    """Never pass the holdout targets to fit/benchmark."""
    keys = pd.read_csv(out / "splits.csv")
    if split == "refit":
        keys = keys.loc[keys.refit]
    else:
        keys = keys.loc[keys.split == split]
    if keys.empty:
        raise ValueError(f"Không có mẫu cho {split}")
    low, high = keys.target_date.min(), keys.target_date.max()
    if split != "holdout" and high >= TEST_DATE:
        raise ValueError("Không cho phép truy cập tháng 11")
    filters = [("target_date", ">=", low), ("target_date", "<=", high)]
    rows = keys[KEY + ["decision_at", "forecast_issued_at"]]
    for file in ["X", "targets"]:
        part = pd.read_parquet(out / (file + ".parquet"), filters=filters)
        rows = rows.merge(part, on=KEY, how="inner", validate="one_to_one")
    if len(rows) != len(keys) or set(rows.station_id) != set(STATIONS):
        raise ValueError(f"Thiếu khóa hoặc trạm ở {split}")
    if split != "holdout":
        cutoff = VALID_START if split == "train" else FINAL_START
        if not (rows.label_available_at <= cutoff).all():
            raise ValueError("Nhãn chưa công bố khi chốt")
    return rows.sort_values(KEY).reset_index(drop=True)
