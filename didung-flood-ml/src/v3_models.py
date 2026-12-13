"""Locked feature comparison and final Ridge artifacts."""
from datetime import date
from pathlib import Path
from time import perf_counter_ns

import numpy as np
import pandas as pd

from tide_benchmark import environment, now
from tide_clean import KEY, STATIONS, digest, write_json
from tide_evaluate import predictions
from tide_strategies import Ridge
from v2_tide_benchmark import checksums, read
from v2_tide_models import metrics, rejection
from v3_features import EPOCH, PERIOD, OPTIONAL, columns
from v3_prepare import FIT_AT, V2, folds, load

CONFIGS = ("raw", "V2", "A", "B", "C", "D", "AB", "ABD", "ABCD")
START, END = date(2026, 12, 2), date(2026, 12, 12)
WINDOW = [str(START), str(END)]
ALPHA = 100.0


def code_hashes():
    return {p.name: digest(p) for p in sorted(Path(__file__).parent.glob("v3_*.py"))}


def fit(x, y, config):
    median = np.nanmedian(x, axis=0)
    values = np.where(np.isnan(x), median, x)
    mean, scale = values.mean(axis=0), values.std(axis=0)
    scale[scale == 0] = 1
    intercept = y.mean()
    coef = Ridge(ALPHA).solve((values - mean)/scale, y - intercept)
    return dict(config=config, features=columns(config), median=median.tolist(), mean=mean.tolist(),
                scale=scale.tolist(), intercept_m=float(intercept), coefficients_m=coef.tolist())


def predict(state, x):
    values = np.where(np.isnan(x), state["median"], x)
    return state["intercept_m"] + ((values - state["mean"]) / state["scale"]) @ state["coefficients_m"]


def infer(payload, frame):
    state = payload["model"]
    if (state["features"] != columns(state["config"]) or payload["station_codes"] != STATIONS
            or payload["alpha"] != ALPHA or payload["version"] != 3):
        raise ValueError("Sai schema V3")
    x = frame[state["features"]].to_numpy(dtype=float)
    correction = predict(state, x)
    if not np.isfinite(correction).all():
        raise ValueError("Dự báo không hữu hạn")
    return correction


def backtest(train, valid, config, fold):
    cols = columns(config)
    x, xt = [f[cols].to_numpy(dtype=float) for f in (train, valid)]
    y = train.residual_m.to_numpy()
    if np.isnan(x).all(axis=0).any():
        return None, None
    elapsed = []
    for i in range(101):
        start = perf_counter_ns()
        model = fit(x, y, config) if cols else None
        mid = perf_counter_ns()
        correction = predict(model, xt) if cols else np.zeros(len(valid))
        stop = perf_counter_ns()
        if i:
            elapsed.append(((mid-start)/1e6, (stop-mid)/1e6))
    med, p95 = np.percentile(elapsed, [50, 95], axis=0)
    timing = dict(fold=fold, config=config, train=len(train), validation=len(valid), repeats=100,
                  fit_ms=med[0] if cols else None, fit_p95_ms=p95[0] if cols else None,
                  predict_ms=med[1], predict_p95_ms=p95[1])
    p = predictions(valid, correction, config, ALPHA if cols else None)
    p["fold"] = fold
    p["has_missing"] = np.isnan(xt).any(axis=1)
    if not np.isfinite(p.error_cm).all():
        raise ValueError("Sai số không hữu hạn")
    return p, timing


def reconcile(p, fold, config):
    # Only the opening month of each season has the same training set as V2.
    path = V2 / ("benchmark" if fold == 1 else "final") / "predictions.csv"
    reference = pd.read_csv(path)
    keep = (reference.strategy == "raw") if config == "raw" else (
        (reference.strategy == "ridge") & (reference.alpha == ALPHA))
    ref = reference.loc[keep & reference.target_date.isin(p.target_date), KEY + ["predicted_m"]]
    paired = p.merge(ref, on=KEY, validate="one_to_one", suffixes=("", "_ref"))
    delta = float((paired.predicted_m - paired.predicted_m_ref).abs().max())
    if len(paired) != len(p) or delta > 1e-8:
        raise ValueError(f"Sai khác V2 ở fold {fold} {config}")
    return dict(fold=fold, config=config, n=len(p), max_abs_m=delta)


def score(p, config):
    alpha = ALPHA if config != "raw" else None
    if set(p.station_id) == set(STATIONS):
        rows = metrics(p, config, alpha)
    else:
        # The short holdout can lack a station. Report only the available subset.
        err = p.error_cm
        per_grade = err.abs().groupby(p.actual_grade).mean().reindex(range(4))
        missing = per_grade[per_grade.isna()].index.tolist()
        row = dict(strategy=config, alpha=alpha, station=p.station_id.iloc[0],
                   n=len(p), days=p.target_date.nunique(), mae_cm=err.abs().mean(),
                   rmse_cm=np.sqrt((err**2).mean()), bias_cm=err.mean(),
                   balanced_mae_cm=None if missing else per_grade.mean(),
                   missing_grades=",".join(map(str, missing)),
                   missed_III=((p.actual_grade == 3) & (p.predicted_grade < 3)).sum(),
                   false_III=((p.actual_grade < 3) & (p.predicted_grade == 3)).sum())
        for i in range(4):
            row[f"grade_{i}"] = (p.actual_grade == i).sum()
            row[f"mae_{i}_cm"] = per_grade[i]
        rows = [dict(row, station="all"), row]
    for r in rows:
        subset = p if r["station"] == "all" else p.loc[p.station_id == r["station"]]
        dates = pd.to_datetime(subset.loc[subset.actual_grade == 3, "target_date"].unique()).sort_values()
        r["days_III"] = len(dates)
        r["runs_III"] = int((dates.to_series().diff().dt.days != 1).sum())
    return rows


def reasons(results, name):
    return [base + "/" + why for base in ("raw", "V2")
            for why in rejection(results[name], results[base])]


def benchmark(run, single=None):
    if (run / "selection.json").exists():
        raise ValueError("Đã khóa lựa chọn")
    data = load(run)
    dest = run / ("benchmark" if not single else f"explore-{single[0]}-{single[1]}")
    dest.mkdir()
    outputs, timings, monthly, reference, invalid = [], [], [], [], []
    for fold, _, tr, va, _ in folds(data):
        if single and single[0] != fold:
            continue
        for config in ([single[1]] if single else CONFIGS):
            p, timing = backtest(data.loc[tr], data.loc[va], config, fold)
            if p is None:
                invalid.append(dict(fold=fold, config=config, reason="all_missing_in_fit"))
                continue
            if fold in (1, 4) and config in ("raw", "V2"):
                reference.append(reconcile(p, fold, config))
            outputs.append(p)
            timings.append(timing)
            monthly.extend(dict(fold=fold, **row) for row in score(p, config))
    write_json(dest / "excluded.json", invalid)
    if not outputs:
        raise ValueError("Không đủ dữ liệu để fit")
    oof = pd.concat(outputs, ignore_index=True)
    by_month = pd.DataFrame(monthly)
    oof.to_csv(dest / "predictions.csv", index=False)
    by_month.to_csv(dest / "fold_metrics.csv", index=False)
    pd.DataFrame(timings).to_csv(dest / "timing.csv", index=False)
    pd.DataFrame(reference).to_csv(dest / "reconciliation.csv", index=False)
    if single:
        print(monthly[0])
        return
    results = {}
    for name in CONFIGS:
        if any(exc["config"] == name for exc in invalid):
            continue
        p = oof.loc[oof.strategy == name]
        if len(p) != 319 or p.duplicated(KEY).any() or p.fold.nunique() != 6:
            raise ValueError(f"Thiếu dự báo OOF {name}")
        results[name] = score(p, name)
        for row in results[name]:
            month = by_month.loc[(by_month.strategy == name) &
                                 (by_month.station == row["station"]), "mae_cm"]
            row.update(mean_month_mae_cm=month.mean(), std_month_mae_cm=month.std(ddof=0))
    eligible = []
    for name, rows in results.items():
        if name not in ("raw", "V2"):
            errors = reasons(results, name)
            rows[0]["rejection"] = "|".join(errors)
            if not errors:
                eligible.append(name)
        print(name, rows[0]["mae_cm"], rows[0]["balanced_mae_cm"], rows[0]["missed_III"],
              rows[0].get("rejection", ""))

    def rank(name):
        r = results[name][0]
        return (r["balanced_mae_cm"], r["mae_cm"], r["rmse_cm"], len(columns(name)), CONFIGS.index(name))

    chosen = min(eligible, key=rank) if eligible else "V2"
    pd.DataFrame([row for rows in results.values() for row in rows]).to_csv(dest / "metrics.csv", index=False)
    oof.assign(abs_cm=oof.error_cm.abs()).groupby(["strategy", "has_missing"]).agg(
        n=("abs_cm", "size"), mae_cm=("abs_cm", "mean")).to_csv(dest / "missing_scores.csv")
    missing = data[OPTIONAL].isna().astype(int)
    missing.assign(month=data.target_date.str[:7], station=data.station_id, n=1).groupby(
        ["month", "station"]).sum().to_csv(dest / "coverage.csv")
    write_json(run / "selection.json", dict(timestamp=now(), chosen=chosen, eligible=eligible,
               features=columns(chosen), alpha=ALPHA, window=WINDOW, configs=CONFIGS,
               rule="both MAEs lower than raw and V2, station MAEs and missed III no higher",
               code=code_hashes(), prepared=digest(run / "prepared.json"),
               outputs=checksums(run, ["benchmark"])))
    print("Chosen", chosen)


def refit(run):
    choice = read(run / "selection.json")
    if (choice["code"] != code_hashes() or choice["prepared"] != digest(run / "prepared.json")
            or choice["outputs"] != checksums(run, ["benchmark"]) or choice["window"] != WINDOW):
        raise ValueError("Quyết định đã thay đổi")
    data = load(run)
    dest = run / "refit"
    dest.mkdir()
    if len(data) != 477 or data.target_date.max() != "2026-11-30" or (data.label_available_at > FIT_AT).any():
        raise ValueError("Sai dữ liệu huấn luyện lại")
    selected = choice["chosen"]
    errors = {}
    for name in dict.fromkeys([selected, "V2"]):
        x = data[columns(name)].to_numpy(dtype=float)
        model = fit(x, data.residual_m.to_numpy(), name)
        payload = dict(version=3, model=model, station_codes=STATIONS, alpha=ALPHA,
                       n_fit=len(x), fit_cutoff=FIT_AT.isoformat(), exported_at=now(),
                       decision="12:00 D-1 Asia/Ho_Chi_Minh", units="m, rain mm",
                       target="observed peak minus forecast peak", cycle_epoch=str(EPOCH),
                       period_days=PERIOD, rain="nha_be 24/72h ending 07:00 D-1",
                       lags=[2, 3, 4], missing="flags before pooled training median imputation",
                       trend="peak minus same edition D-1, peak minus previous edition D",
                       selection_sha256=digest(run / "selection.json"))
        path = dest / ("model.json" if name == selected else "baseline.json")
        write_json(path, payload)
        delta = infer(read(path), data) - predict(model, x)
        errors[name] = float(np.max(np.abs(delta)))
        if not errors[name] <= 1e-8:
            raise ValueError("Xuất JSON thay đổi dự đoán")
    write_json(dest / "roundtrip.json", errors)
    write_json(run / "lock.json", dict(timestamp=now(), chosen=selected, window=WINDOW,
               environment=environment(), code=code_hashes(), rule=choice["rule"],
               baselines=["raw", "V2 refit 477"], prepared=digest(run / "prepared.json"),
               selection=digest(run / "selection.json"), models=checksums(run, ["refit"])))
    (run / "lock.sha256").write_text(digest(run / "lock.json") + "\n")
    print("Locked", selected, errors)
