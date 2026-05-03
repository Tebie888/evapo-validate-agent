from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

REQUIRED_COLUMNS = {"date", "region", "event_type", "severity", "reference_anomaly", "product_anomaly"}


def validate_extreme_event_response(path: str | Path) -> dict:
    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"过渡尺度验证缺少字段: {', '.join(sorted(missing))}")

    for col in ["severity", "reference_anomaly", "product_anomaly"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["severity", "reference_anomaly", "product_anomaly"])

    df["response_error"] = df["product_anomaly"] - df["reference_anomaly"]
    df["absolute_response_error"] = df["response_error"].abs()
    df["direction_match"] = np.sign(df["reference_anomaly"]) == np.sign(df["product_anomaly"])
    df["weighted_error"] = df["absolute_response_error"] * df["severity"]

    event_summary = (
        df.groupby("event_type")[["absolute_response_error", "weighted_error", "direction_match"]]
        .mean()
        .reset_index()
        .round(4)
        .to_dict(orient="records")
    )

    direction_rate = float(df["direction_match"].mean()) if len(df) else 0
    mean_weighted_error = float(df["weighted_error"].mean()) if len(df) else 0
    if direction_rate >= 0.85 and mean_weighted_error <= 0.12:
        grade = "A-响应稳定"
    elif direction_rate >= 0.7 and mean_weighted_error <= 0.2:
        grade = "B-响应基本可靠"
    elif direction_rate >= 0.55:
        grade = "C-响应需修正"
    else:
        grade = "D-极端事件响应弱"

    return {
        "scale": "transition",
        "records": int(len(df)),
        "summary": {
            "mean_absolute_response_error": round(float(df["absolute_response_error"].mean()), 4) if len(df) else 0,
            "mean_weighted_error": round(mean_weighted_error, 4),
            "direction_match_rate": round(direction_rate, 4),
            "grade": grade,
        },
        "by_event_type": event_summary,
        "table": df.round(4).to_dict(orient="records"),
    }
