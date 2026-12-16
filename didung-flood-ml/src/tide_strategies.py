"""Residual correction in metres. Predictors never receive measured levels."""

import numpy as np

from tide_clean import STATIONS
from tide_features import FEATURES

ALPHAS = (0.01, 0.1, 1.0, 10.0, 100.0)


class Raw:
    name = "raw"

    def fit(self, x, y):
        return self

    def predict_residual(self, x):
        return np.zeros(len(x))

    def export(self):
        return {"strategy": self.name, "correction_m": 0.0}


class Median:
    name = "median"

    def fit(self, x, y):
        self.offsets = {s: float(np.median(y[x[:, 1] == code])) for s, code in STATIONS.items()}
        return self

    def predict_residual(self, x):
        offsets = np.array([self.offsets[s] for s in STATIONS])
        return offsets[x[:, 1].astype(int)]

    def export(self):
        return {"strategy": self.name, "station_offsets_m": self.offsets}


class Linear:
    name = "ols"
    alpha = None

    def solve(self, z, yc):
        weights, _, self.rank, _ = np.linalg.lstsq(z, yc, rcond=None)
        return weights

    def fit(self, x, y):
        self.mean = x.mean(axis=0)
        std = x.std(axis=0)
        self.constant = [name for name, val in zip(FEATURES, std) if val == 0]
        self.scale = np.where(std == 0, 1, std)
        self.intercept = float(y.mean())
        self.weights = self.solve((x - self.mean) / self.scale, y - self.intercept)
        return self

    def predict_residual(self, x):
        return self.intercept + ((x - self.mean) / self.scale) @ self.weights

    def export(self):
        state = dict(strategy=self.name, alpha=self.alpha, intercept_m=self.intercept,
                     coefficients_m=self.weights.tolist(), mean=self.mean.tolist(),
                     scale=self.scale.tolist(), constant_feature_warning=self.constant)
        if self.name == "ols":
            state["rank"] = int(self.rank)
        return state


class Ridge(Linear):
    name = "ridge"

    def __init__(self, alpha=1.0):
        if not np.isfinite(alpha) or alpha <= 0:
            raise ValueError("Alpha phải dương và hữu hạn")
        self.alpha = alpha

    def solve(self, z, yc):
        lower = np.linalg.cholesky(z.T @ z + self.alpha * np.eye(z.shape[1]))
        return np.linalg.solve(lower.T, np.linalg.solve(lower, z.T @ yc))


REGISTRY = {cls.name: cls for cls in (Raw, Median, Linear, Ridge)}


def arrays(frame):
    x = frame[FEATURES].to_numpy(dtype=float)
    y = frame.residual_m.to_numpy(dtype=float)
    if (not np.isfinite(x).all() or not np.isfinite(y).all()
            or set(x[:, 1]) != set(STATIONS.values())):
        raise ValueError("Dữ liệu không hữu hạn hoặc thiếu trạm")
    return x, y


def restore(payload):
    """Reload an exported model, including feature order and station encoding."""
    if payload["features"] != FEATURES or payload["station_codes"] != STATIONS:
        raise ValueError("Schema của mô hình khác dữ liệu")
    state = payload["model"]
    cls = REGISTRY[state["strategy"]]
    model = cls(state["alpha"]) if cls is Ridge else cls()
    if isinstance(model, Linear):
        model.mean = np.array(state["mean"])
        model.scale = np.array(state["scale"])
        model.intercept = state["intercept_m"]
        model.weights = np.array(state["coefficients_m"])
    elif isinstance(model, Median):
        model.offsets = state["station_offsets_m"]
    return model
