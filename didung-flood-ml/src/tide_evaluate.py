"""Score common rows, freeze a validation decision and audit the exported JSON."""

import json
from time import perf_counter_ns

import numpy as np
import pandas as pd

from tide_clean import KEY, STATIONS, digest, write_json
from tide_eda import grades
from tide_features import FEATURES, FINAL_START, dataset
from tide_strategies import REGISTRY, arrays, restore


def config_name(name, alpha):
    return name if alpha is None else f"{name}-{alpha}"


def predictions(frame, correction, name, alpha):
    if correction.shape != (len(frame),) or not np.isfinite(correction).all():
        raise ValueError("Số dòng hoặc giá trị hiệu chỉnh không hợp lệ")
    result = frame[KEY + ["decision_at", "forecast_peak_m", "observed_peak_m"]].copy()
    result["strategy"] = name
    result["alpha"] = alpha if alpha is not None else np.nan
    result["correction_m"] = correction
    result["predicted_m"] = result.forecast_peak_m + result.correction_m
    result["error_cm"] = (result.observed_peak_m - result.predicted_m) * 100
    result["actual_grade"] = grades(result.observed_peak_m)
    result["predicted_grade"] = grades(result.predicted_m)
    result["forecast_issued_at"] = frame.forecast_issued_at
    return result


def scores(p, name, alpha):
    result = []
    for station in ["all", *STATIONS]:
        rows = p if station == "all" else p.loc[p.station_id == station]
        err = rows.error_cm.to_numpy()
        raw = ((rows.observed_peak_m - rows.forecast_peak_m) * 100).abs().mean()
        mae = float(np.abs(err).mean())
        diff = rows.predicted_grade - rows.actual_grade
        counts = np.bincount(rows.actual_grade, minlength=4)
        result.append(dict(
            strategy=name, alpha=alpha, station=station, n=len(rows),
            days=rows.target_date.nunique(), mae_cm=mae,
            rmse_cm=float(np.sqrt(np.mean(err**2))), bias_cm=float(err.mean()),
            improvement_pct=float(100 * (raw - mae) / raw) if raw else None,
            correct=int((diff == 0).sum()), below=int((diff < 0).sum()), above=int((diff > 0).sum()),
            missed_III=int(((rows.actual_grade == 3) & (diff < 0)).sum()),
            **{f"grade_{i}": int(n) for i, n in enumerate(counts)},
        ))
    return result


def fit_score(train, target, name, alpha=None, repeats=0):
    x, y = arrays(train)
    xt, _ = arrays(target)
    cls = REGISTRY[name]
    kwargs = {} if alpha is None else {"alpha": alpha}
    model = cls(**kwargs).fit(x, y)
    correction = model.predict_residual(xt)
    timings = {}
    if repeats:
        fit, predict = [], []
        for _ in range(repeats):
            trial = cls(**kwargs)
            start = perf_counter_ns()
            trial.fit(x, y)
            mid = perf_counter_ns()
            trial.predict_residual(xt)
            end = perf_counter_ns()
            fit.append((mid - start) / 1e6)
            predict.append((end - mid) / 1e6)
        timings = dict(strategy=name, alpha=alpha, n_fit=len(x), n_predict=len(xt), repeats=repeats,
                       fit_median_ms=np.median(fit) if name != "raw" else None,
                       fit_p95_ms=np.percentile(fit, 95) if name != "raw" else None,
                       predict_median_ms=np.median(predict), predict_p95_ms=np.percentile(predict, 95))
    p = predictions(target, correction, name, alpha)
    return model, p, scores(p, name, alpha), timings


def criteria(rows, baseline):
    """Ordered lists are [pooled, Phú An, Nhà Bè]."""
    reasons = []
    if rows[0]["mae_cm"] >= baseline[0]["mae_cm"]:
        reasons.append("MAE gộp không giảm")
    for r, b in zip(rows[1:], baseline[1:], strict=True):
        if r["mae_cm"] > b["mae_cm"]:
            reasons.append("MAE tăng tại " + r["station"])
    if rows[0]["missed_III"] > baseline[0]["missed_III"]:
        reasons.append("tăng bỏ sót cấp III")
    return reasons


def select(results):
    ridge = min((r for r in results.values() if r[0]["strategy"] == "ridge"),
                key=lambda r: (r[0]["mae_cm"], r[0]["rmse_cm"], -r[0]["alpha"]))
    candidates = {"median": results["median"], "ols": results["ols"], "ridge": ridge}
    rejected = {k: criteria(v, results["raw"]) for k, v in candidates.items()}
    eligible = [k for k in candidates if not rejected[k]]
    winner = min(eligible, key=lambda k: (candidates[k][0]["mae_cm"],
                                         candidates[k][0]["rmse_cm"]), default="raw")
    return dict(selected=winner, ridge_alpha=ridge[0]["alpha"], reasons=rejected,
                validation_grade_III=results["raw"][0]["grade_3"], validation_scores=results,
                rule="MAE pooled ↓, no station MAE increase, no extra missed III; RMSE then median/ols/ridge")


def evaluate(run, out, decision):
    train = dataset(run / "features", "refit")
    target = dataset(run / "features", "holdout")
    results, models, frames = {}, {}, []
    for name in REGISTRY:
        alpha = decision["ridge_alpha"] if name == "ridge" else None
        model, p, metrics, _ = fit_score(train, target, name, alpha)
        models[name] = model
        results[name] = metrics
        frames.append(p)
    pd.concat(frames, ignore_index=True).to_csv(out / "predictions.csv", index=False)
    pd.DataFrame([r for group in results.values() for r in group]).to_csv(out / "metrics.csv", index=False)
    chosen = decision["selected"]
    reasons = (criteria(results[chosen], results["raw"]) if chosen != "raw"
               else ["không phương pháp nào đạt điều kiện validation"])
    if not decision["validation_grade_III"] or not results["raw"][0]["grade_3"]:
        reasons.append("thiếu cấp III trên validation hoặc holdout")
    effective = "raw" if reasons else chosen
    payload = dict(version=1, effective=effective, validation_choice=chosen, fallback_reasons=reasons,
                   decision="12:00 Asia/Ho_Chi_Minh on D-1", refit_cutoff=FINAL_START.isoformat(),
                   target="daily maximum at station on D", height_unit="m", features=FEATURES,
                   station_codes=STATIONS, model=models[effective].export(),
                   research_models={name: model.export() for name, model in models.items()
                                    if name != effective}, refit_n=len(train),
                   selection_sha256=digest(run / "benchmark/selection.json"),
                   manifest_sha256=digest(run / "manifest.json"))
    write_json(out / "model.json", payload)
    saved = json.loads((out / "model.json").read_text())
    x, _ = arrays(train)
    errors = {}
    states = {effective: saved["model"], **saved["research_models"]}
    for name, fitted in models.items():
        reloaded = restore({**saved, "model": states[name]})
        gap = np.abs(reloaded.predict_residual(x) - fitted.predict_residual(x))
        errors[name] = float(gap.max())
    write_json(out / "roundtrip.json", errors)
    if not all(np.isfinite(x) and x <= 1e-8 for x in errors.values()):
        raise ValueError("Không thể tái lập hệ số sau khi đọc JSON")
    report(run, out, decision, results, payload, errors)


def metric_table(groups):
    lines = ["| Phương pháp | Trạm | n | MAE cm | RMSE cm | Bias cm | So với gốc | Bỏ sót III |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for rows in groups.values():
        for r in rows:
            name = config_name(r["strategy"], r["alpha"])
            change = "—" if r["improvement_pct"] is None else f"{r['improvement_pct']:+.2f}%"
            lines.append(f"| {name} | {r['station']} | {r['n']} | {r['mae_cm']:.3f} | "
                         f"{r['rmse_cm']:.3f} | {r['bias_cm']:+.3f} | {change} | "
                         f"{r['missed_III']}/{r['grade_3']} |")
    return lines


def report(run, out, choice, scores_final, payload, errors):
    selected = choice["selected"]
    validation = {k: rows for k, rows in choice["validation_scores"].items()
                  if rows[0]["strategy"] != "ridge" or rows[0]["alpha"] == choice["ridge_alpha"]}
    timing = pd.read_csv(run / "benchmark/timing.csv")
    why = ", ".join(payload["fallback_reasons"]) or "giữ được mức cải thiện theo tiêu chí đã khóa"
    lines = [
        "# Hiệu chỉnh đỉnh triều ngày mai · Phú An và Nhà Bè", "",
        f"Validation chọn **{selected}**. Kết luận ngoại tuyến **{payload['effective']}** vì {why}. "
        f"Ridge dùng α = {choice['ridge_alpha']}. Sai số dương nghĩa là dự báo thấp.",
        "", "## Validation 01–30/10/2025", "",
        *metric_table(validation), "",
        "[Toàn bộ lưới validation](../benchmark/validation_metrics.csv) · [Quyết định đã khóa](../benchmark/selection.json)",
        "", "## Đánh giá cuối 01–30/11/2025", "",
        f"Refit trên {payload['refit_n']} dòng. Chỉ so phương pháp đã khóa với bản tin gốc để quyết định. "
        "Các phương pháp khác được ghi nhận để đối chiếu, không chọn lại.", "",
        *metric_table(scores_final), "",
        "## Thời gian CPU trên validation, mili giây mỗi lô", "",
        "| Cấu hình | Fit trung vị | Fit P95 | Predict trung vị | Predict P95 |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in timing.itertuples():
        label = config_name(row.strategy, row.alpha if pd.notna(row.alpha) else None)
        times = [row.fit_median_ms, row.fit_p95_ms, row.predict_median_ms, row.predict_p95_ms]
        lines.append("| " + label + " | " + " | ".join("—" if pd.isna(t) else f"{t:.6f}" for t in times) + " |")
    lines += ["", f"Mỗi cấu hình đo {timing.repeats.iloc[0]} lần sau một lần làm nóng. "
              "Không cộng thời gian đọc tệp và EDA. Sai lệch lớn nhất khi đọc lại JSON "
              f"trên tập refit là {max(errors.values()):.3g} m.", "",
              "## Giới hạn", "",
              "Hai trạm, một mùa và chỉ ngày có đủ hai đỉnh mỗi phía. Giờ in trên bản tin là đại diện "
              "cho thời điểm khả dụng. Các ngày lân cận có thể cùng đợt triều. Không suy ra độ sâu ngập, "
              "giờ ngập hoặc xác suất đường bị ngập từ kết quả này.", "",
              f"Tái lập theo README của didung-flood-ml với run ID mới. Run gốc {run.name}. "
              "[EDA](../eda/eda.md) · [Đầu vào](../manifest.json) · [Kết quả từng dòng](predictions.csv)"]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
