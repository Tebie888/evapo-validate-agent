from __future__ import annotations

from dataclasses import dataclass, asdict
import math
from typing import Iterable

import numpy as np
import pandas as pd


@dataclass
class MetricSummary:
    count: int
    r: float | None
    rmse: float
    mae: float
    bias: float
    mre: float | None
    mean_observed: float
    mean_product: float
    grade: str

    def to_dict(self) -> dict:
        return asdict(self)


def _round_or_none(value: float | None, digits: int = 4) -> float | None:
    if value is None:
        return None
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return round(float(value), digits)


def safe_numeric(series: Iterable) -> np.ndarray:
    values = pd.to_numeric(pd.Series(series), errors="coerce").dropna().to_numpy(dtype=float)
    return values


def pearson_r(observed: Iterable, predicted: Iterable) -> float | None:
    obs = safe_numeric(observed)
    pred = safe_numeric(predicted)
    n = min(len(obs), len(pred))
    if n < 2:
        return None
    obs = obs[:n]
    pred = pred[:n]
    if np.std(obs) == 0 or np.std(pred) == 0:
        return None
    return _round_or_none(float(np.corrcoef(obs, pred)[0, 1]))


def rmse(observed: Iterable, predicted: Iterable) -> float:
    obs = safe_numeric(observed)
    pred = safe_numeric(predicted)
    n = min(len(obs), len(pred))
    if n == 0:
        return 0.0
    return round(float(np.sqrt(np.mean((pred[:n] - obs[:n]) ** 2))), 4)


def mae(observed: Iterable, predicted: Iterable) -> float:
    obs = safe_numeric(observed)
    pred = safe_numeric(predicted)
    n = min(len(obs), len(pred))
    if n == 0:
        return 0.0
    return round(float(np.mean(np.abs(pred[:n] - obs[:n]))), 4)


def bias(observed: Iterable, predicted: Iterable) -> float:
    obs = safe_numeric(observed)
    pred = safe_numeric(predicted)
    n = min(len(obs), len(pred))
    if n == 0:
        return 0.0
    return round(float(np.mean(pred[:n] - obs[:n])), 4)


def mre(observed: Iterable, predicted: Iterable) -> float | None:
    obs = safe_numeric(observed)
    pred = safe_numeric(predicted)
    n = min(len(obs), len(pred))
    if n == 0:
        return None
    obs = obs[:n]
    pred = pred[:n]
    valid = np.abs(obs) > 1e-8
    if valid.sum() == 0:
        return None
    return round(float(np.mean(np.abs((pred[valid] - obs[valid]) / obs[valid]))), 4)


def grade_metric(r_value: float | None, rmse_value: float, observed_mean: float) -> str:
    normalized_rmse = rmse_value / observed_mean if observed_mean > 1e-8 else 999
    if r_value is not None and r_value >= 0.85 and normalized_rmse <= 0.18:
        return "A-高一致性"
    if r_value is not None and r_value >= 0.7 and normalized_rmse <= 0.28:
        return "B-可用"
    if r_value is not None and r_value >= 0.5 and normalized_rmse <= 0.4:
        return "C-需校正"
    return "D-风险较高"


def summarize_metrics(df: pd.DataFrame, observed_col: str, product_col: str) -> MetricSummary:
    cleaned = df[[observed_col, product_col]].copy()
    cleaned[observed_col] = pd.to_numeric(cleaned[observed_col], errors="coerce")
    cleaned[product_col] = pd.to_numeric(cleaned[product_col], errors="coerce")
    cleaned = cleaned.dropna()

    obs = cleaned[observed_col].to_numpy(dtype=float)
    pred = cleaned[product_col].to_numpy(dtype=float)
    mean_obs = float(np.mean(obs)) if len(obs) else 0.0
    mean_pred = float(np.mean(pred)) if len(pred) else 0.0
    r_value = pearson_r(obs, pred)
    rmse_value = rmse(obs, pred)

    return MetricSummary(
        count=int(len(cleaned)),
        r=r_value,
        rmse=rmse_value,
        mae=mae(obs, pred),
        bias=bias(obs, pred),
        mre=mre(obs, pred),
        mean_observed=round(mean_obs, 4),
        mean_product=round(mean_pred, 4),
        grade=grade_metric(r_value, rmse_value, mean_obs),
    )
