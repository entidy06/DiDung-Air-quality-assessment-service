"""V2 training weights, per-grade errors and validation-only ranking."""
from time import perf_counter_ns

import numpy as np
import pandas as pd

from tide_eda import grades
from tide_evaluate import predictions, scores
from tide_features import FEATURES
from tide_strategies import ALPHAS, REGISTRY, Ridge, arrays, restore


def balanced_weights(observed):
    labels = grades(observed)
    sizes = np.bincount(labels, minlength=4)
    if not sizes.all():
        raise ValueError("Thiếu cấp khi fit. Bổ sung lịch sử trước khi mở test.")
    weights = len(labels) / (4 * sizes)
    if not np.allclose(np.bincount(labels, weights=weights[labels]), len(labels) / 4):
        raise ValueError("Tổng trọng số theo cấp không bằng nhau")
    return labels, sizes, weights


class WeightedRidge(Ridge):
    name = "weighted_ridge"

    def fit(self, x, y):
        # y is the signed residual in metres, so x_peak + y recovers the training target.
        labels, sizes, weights = balanced_weights(x[:, FEATURES.index("forecast_peak_m")] + y)
        w = weights[labels]
        self.counts = sizes.tolist()
        self.by_grade = weights.tolist()
        self.mean = x.mean(axis=0)
        std = x.std(axis=0)
        self.constant = [name for name, val in zip(FEATURES, std) if val == 0]
        self.scale = np.where(std == 0, 1, std)
        z = (x - self.mean) / self.scale
        # Center in the weighted measure to leave the intercept unpenalized.
        center = np.average(z, axis=0, weights=w)
        offset = np.average(y, weights=w)
        root = np.sqrt(w)
        self.weights = self.solve((z - center) * root[:, None], (y - offset) * root)
        self.intercept = float(offset - center @ self.weights)
        return self

    def export(self):
        return dict(super().export(), counts=self.counts, grade_weights=self.by_grade)


METHODS = {**REGISTRY, WeightedRidge.name: WeightedRidge}
GRID = [(name, alpha) for name in METHODS
        for alpha in (ALPHAS if issubclass(METHODS[name], Ridge) else [None])]


def load_model(payload):
    # At inference both Ridge variants use the same linear transformation.
    if payload["model"]["strategy"] == WeightedRidge.name:
        state = payload["model"]
        return restore(dict(payload, model=dict(state, strategy="ridge")))
    return restore(payload)


def metrics(frame, name, alpha):
    result = scores(frame, name, alpha)
    for row in result:
        station = row["station"]
        group = frame if station == "all" else frame.loc[frame.station_id == station]
        by_grade = group.error_cm.abs().groupby(group.actual_grade).mean().reindex(range(4))
        missing = by_grade[by_grade.isna()].index.tolist()
        row["missing_grades"] = ",".join(map(str, missing))
        row["balanced_mae_cm"] = None if missing else float(by_grade.mean())
        row["false_III"] = int(((group.actual_grade < 3) & (group.predicted_grade == 3)).sum())
        for i in range(4):
            row[f"mae_{i}_cm"] = None if i in missing else float(by_grade[i])
    return result


def rejection(rows, raw):
    reasons = []
    for k in ("mae_cm", "balanced_mae_cm"):
        if rows[0][k] is None or raw[0][k] is None:
            reasons.append("missing_grade")
        elif rows[0][k] >= raw[0][k]:
            reasons.append(k)
    for r, baseline in zip(rows[1:], raw[1:], strict=True):
        if r["mae_cm"] > baseline["mae_cm"]:
            reasons.append(r["station"])
    if rows[0]["missed_III"] > raw[0]["missed_III"]:
        reasons.append("missed_III")
    return reasons


def rank(item):
    key, rows = item
    overall = rows[0]
    balanced = overall["balanced_mae_cm"]
    return (float("inf") if balanced is None else balanced, overall["mae_cm"],
            overall["rmse_cm"], list(METHODS).index(key[0]), -(key[1] or 0))


def select(results):
    raw = results["raw", None]
    accepted = {k: v for k, v in results.items() if k[0] != "raw" and not rejection(v, raw)}
    choice = min(accepted.items(), key=rank)[0] if accepted else ("raw", None)
    # Prefer eligible configurations within every family, even for comparisons.
    # When none qualify, keep the top diagnostic model without making it eligible.
    finalists = []
    for name in METHODS:
        eligible = [(k, v) for k, v in accepted.items() if k[0] == name]
        pool = eligible or [(k, v) for k, v in results.items() if k[0] == name]
        finalists.append(min(pool, key=rank)[0])
    return choice, finalists


def run_grid(fit, target, configs, out, repeats=0):
    out.mkdir()
    x, y = arrays(fit)
    xt, _ = arrays(target)
    labels, sizes, weights = balanced_weights(fit.observed_peak_m)
    fit[["station_id", "target_date"]].assign(grade=labels, weight=weights[labels]).to_csv(
        out / "weights.csv", index=False)
    pd.DataFrame(dict(grade=range(4), count=sizes, weight=weights,
                      total=sizes * weights)).to_csv(out / "weight_summary.csv", index=False)
    results, models, forecasts, timings = {}, {}, [], []
    for name, alpha in configs:
        cls = METHODS[name]
        kwargs = {} if alpha is None else {"alpha": alpha}
        model = cls(**kwargs).fit(x, y)
        pf = predictions(target, model.predict_residual(xt), name, alpha)
        if len(pf) != len(target) or not np.isfinite(pf.error_cm).all():
            raise ValueError("Dự báo không hợp lệ")
        forecasts.append(pf)
        models[name, alpha] = model
        results[name, alpha] = metrics(pf, name, alpha)
        if not repeats:
            continue
        elapsed = []
        for _ in range(repeats):
            trial = cls(**kwargs)
            t = perf_counter_ns()
            trial.fit(x, y)
            mid = perf_counter_ns()
            trial.predict_residual(xt)
            elapsed.append(((mid - t) / 1e6, (perf_counter_ns() - mid) / 1e6))
        median, p95 = np.percentile(elapsed, [50, 95], axis=0)
        timings.append(dict(strategy=name, alpha=alpha, n_fit=len(fit), n_predict=len(target),
                            repeats=repeats, fit_median_ms=median[0] if name != "raw" else None,
                            fit_p95_ms=p95[0] if name != "raw" else None,
                            predict_median_ms=median[1], predict_p95_ms=p95[1]))
    if timings:
        pd.DataFrame(timings).to_csv(out / "timing.csv", index=False)
    for key, rows in results.items():
        if ("raw", None) in results and key[0] != "raw":
            rows[0]["rejection"] = "|".join(rejection(rows, results["raw", None]))
    pd.DataFrame([r for group in results.values() for r in group]).to_csv(out / "metrics.csv", index=False)
    pd.concat(forecasts, ignore_index=True).to_csv(out / "predictions.csv", index=False)
    return results, models
