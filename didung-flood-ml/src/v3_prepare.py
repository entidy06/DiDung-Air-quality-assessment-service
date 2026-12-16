"""Reconcile V2 sources, construct feature lineage and purged monthly folds."""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from tide_clean import KEY, ROOT, digest, write_json
from tide_eda import NAMES, grades
from v2_tide_archive import YEARS, inventory
from v2_tide_benchmark import RUNS, checksums, fingerprint, read
from v3_features import Calendar, DAY, GROUPS, OPTIONAL, columns, noon

V2 = RUNS / "three_seasons_v2"
FIT_AT = noon(date(2026, 12, 1))
MONTHS = [f"{y}-{m:02}" for y in (2025, 2026) for m in (9, 10, 11)]
COUNTS = [(158, 52), (208, 52), (261, 54), (316, 54), (368, 52), (420, 55)]


def verify_sources():
    deps = fingerprint()
    previous = read(V2 / "manifest.json")
    selection = read(V2 / "selection.json")
    if deps["inventory"] != previous["dependencies"]["inventory"]:
        raise ValueError("Danh mục PDF khác V2")
    expected = {**previous["prepared"], **selection["validation"], **read(V2 / "completed.json")["files"]}
    for name, checksum in expected.items():
        if digest(V2 / name) != checksum:
            raise ValueError(f"Thay đổi dữ liệu V2: {name}")
    deps["v2_sources"] = {k: digest(V2 / k) for k in
                          ("manifest.json", "selection.json", "completed.json")}
    deps["prepare"] = {k: digest(Path(__file__).with_name(k))
                       for k in ("v3_prepare.py", "v3_features.py")}
    return deps


def folds(rows):
    for fold, (month, expected) in enumerate(zip(MONTHS, COUNTS, strict=True), 1):
        first = date.fromisoformat(month + "-01")
        cutoff = noon(first - DAY)
        valid = rows.target_date.str.startswith(month)
        past = rows.target_date < str(first)
        train = past & (rows.label_available_at <= cutoff)
        if (train.sum(), valid.sum()) != expected or (train & valid).any():
            raise ValueError(f"Sai số khóa ở fold {fold}")
        yield fold, cutoff, train, valid, past & ~train


def draw(frame, dest):
    data = frame.loc[frame.target_date.str.startswith("2024")].copy()
    data[columns("ABCD") + ["residual_m"]].corr().to_csv(dest / "train_correlations.csv")
    data["error_cm"] = data.residual_m * 100
    data["grade"] = grades(data.observed_peak_m)
    data.groupby(["station_id", data.target_date.str[:7], "grade"]).agg(
        n=("grade", "size"), mae_cm=("error_cm", lambda v: v.abs().mean()),
        bias_cm=("error_cm", "mean")).to_csv(dest / "train_summary.csv")
    fig, axes = plt.subplots(2, 1, figsize=(10, 5), layout="constrained")
    for ax, (station, name) in zip(axes, NAMES.items()):
        s = data.loc[data.station_id == station].set_index("target_date").reindex(
            pd.date_range("2024-09-01", "2024-11-30").strftime("%Y-%m-%d"))
        ax.axhline(0, color="#bcc5ca", lw=1)
        ax.plot(s.error_cm.to_numpy(), ".-", color="#0a7269", label="Sai số ngày D")
        ax.plot(s.residual_lag2_m.to_numpy()*100, ".--", color="#b0641a", label="Sai số D−2")
        ax.set_xticks(range(0, 91, 10), [t[8:]+"/"+t[5:7] for t in s.index[::10]])
        ax.set_title(name, loc="left")
        ax.set_ylabel("Sai số (cm)")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(ncols=2, fontsize=8)
    fig.savefig(dest / "lag.png", dpi=140)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True, layout="constrained")
    groups = ["0", "(0, 10]", "> 10", "Thiếu"]
    data["rain_group"] = np.select([data.rain_nha_be_24h_mm.eq(0),
                                    data.rain_nha_be_24h_mm.le(10),
                                    data.rain_nha_be_24h_mm.gt(10)], groups[:3], default=groups[3])
    for ax, (station, name) in zip(axes, NAMES.items()):
        s = data.loc[data.station_id == station]
        values = [s.loc[s.rain_group == g, "error_cm"].to_numpy() for g in groups]
        ax.axhline(0, lw=1, color="#bfc9cb")
        ax.boxplot(values, tick_labels=[f"{g}\nn={len(v)}" for g, v in zip(groups, values)],
                   medianprops={"color": "#b0641a", "linewidth": 2})
        ax.set_title(name)
        ax.set_xlabel("Mưa Nhà Bè 24 giờ (mm)")
    axes[0].set_ylabel("Sai số (cm)")
    fig.savefig(dest / "rain.png", dpi=140)
    plt.close(fig)


def prepare(run):
    dependencies = verify_sources()
    run.mkdir(parents=True, exist_ok=False)
    dest = run / "data"
    dest.mkdir()
    calendar = Calendar()
    frames, editions = [], []
    for year, part in YEARS.items():
        frame = pd.read_parquet(V2 / part / "daily_pairs.parquet")
        frames.append(frame)
        for r in inventory(year).itertuples():
            day = date.fromisoformat(r.day)
            if day.month == 12:  # do not parse December predictors before the model is frozen
                continue
            editions.append(dict(calendar.add(day, ROOT / r.file, r.url), sha256=r.sha256))
    pd.DataFrame(editions).to_csv(dest / "editions.csv", index=False)
    pairs = pd.concat(frames, ignore_index=True).sort_values(["target_date", "station_id"])
    if len(pairs) != 477 or pairs.duplicated(KEY).any() or (pairs.label_available_at > FIT_AT).any():
        raise ValueError("Mẫu huấn luyện không khớp V2")
    features = []
    for p in pairs.itertuples():
        day = date.fromisoformat(p.target_date)
        r = calendar.row(p.station_id, day)
        if (not r or r["forecast_issued_at"] != p.forecast_issued_at
                or r["forecast_peak_m"] != p.forecast_peak_m
                or r["forecast_peak_gap_m"] != p.forecast_peak_m - p.forecast_second_m
                or r["decision_at"] != p.decision_at):
            raise ValueError(f"Dự báo khác V2: {day} {p.station_id}")
        features.append(r)
        calendar.observe(p.station_id, day, p.observed_peak_m, p.label_available_at, p.observed_source)
    x = pd.DataFrame(features)
    y = pairs[KEY + ["label_available_at", "observed_peak_m", "observed_source"]].copy()
    y["residual_m"] = pairs.observed_peak_m - pairs.forecast_peak_m
    x.to_parquet(dest / "X.parquet", index=False)
    y.to_parquet(dest / "targets.parquet", index=False)
    pd.DataFrame(calendar.audit).to_csv(dest / "lineage.csv", index=False)
    frame = x.merge(y, on=KEY, validate="one_to_one")
    if not np.allclose(frame[GROUPS["D"]].pow(2).sum(axis=1), 1):
        raise ValueError("Sai biến chu kỳ")
    plan = []
    for fold, cutoff, train, valid, gap in folds(frame):
        subset = frame[KEY + ["label_available_at"]].assign(
            fold=fold, cutoff=cutoff, role=np.select([train, valid, gap],
                ["fit", "validation", "late_label"], default="future"))
        plan.append(subset)
    pd.concat(plan).to_csv(dest / "folds.csv", index=False)
    draw(frame, dest)
    write_json(run / "prepared.json", dict(dependencies=dependencies, files=checksums(run, ["data"])))
    print("477 keys verified. Missing:", x[OPTIONAL].isna().sum().to_dict())


def load(run):
    receipt = read(run / "prepared.json")
    if receipt["dependencies"] != verify_sources() or receipt["files"] != checksums(run, ["data"]):
        raise ValueError("Nguồn, dữ liệu hoặc mã chuẩn bị đã thay đổi")
    dest = run / "data"
    return pd.read_parquet(dest / "X.parquet").merge(
        pd.read_parquet(dest / "targets.parquet"), on=KEY, validate="one_to_one")
