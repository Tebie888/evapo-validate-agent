from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

REQUIRED_COLUMNS = {"period", "basin", "precipitation", "runoff", "storage_change", "product_et"}


def validate_basin_balance(path: str | Path) -> dict:
    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"面尺度验证缺少字段: {', '.join(sorted(missing))}")

    for col in ["precipitation", "runoff", "storage_change", "product_et"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["precipitation", "runoff", "storage_change", "product_et"])

    df["water_balance_et"] = df["precipitation"] - df["runoff"] - df["storage_change"]
    df["closure_error"] = df["product_et"] - df["water_balance_et"]
    df["relative_closure_error"] = np.where(
        np.abs(df["water_balance_et"]) > 1e-8,
        df["closure_error"] / df["water_balance_et"],
        np.nan,
    )

    abs_relative = df["relative_closure_error"].abs().dropna()
    mean_abs_relative = float(abs_relative.mean()) if len(abs_relative) else None
    if mean_abs_relative is None:
        grade = "D-数据不足"
    elif mean_abs_relative <= 0.15:
        grade = "A-闭合较好"
    elif mean_abs_relative <= 0.25:
        grade = "B-基本可用"
    elif mean_abs_relative <= 0.4:
        grade = "C-需校正"
    else:
        grade = "D-闭合风险高"

    basin_summary = (
        df.groupby("basin")[["water_balance_et", "product_et", "closure_error", "relative_closure_error"]]
        .mean()
        .reset_index()
        .round(4)
        .to_dict(orient="records")
    )

    return {
        "scale": "basin",
        "records": int(len(df)),
        "summary": {
            "mean_water_balance_et": round(float(df["water_balance_et"].mean()), 4) if len(df) else 0,
            "mean_product_et": round(float(df["product_et"].mean()), 4) if len(df) else 0,
            "mean_closure_error": round(float(df["closure_error"].mean()), 4) if len(df) else 0,
            "mean_abs_relative_closure_error": round(mean_abs_relative, 4) if mean_abs_relative is not None else None,
            "grade": grade,
        },
        "by_basin": basin_summary,
        "table": df.round(4).to_dict(orient="records"),
    }
