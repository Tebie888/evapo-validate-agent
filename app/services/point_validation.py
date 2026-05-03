from __future__ import annotations

from pathlib import Path
import pandas as pd

from app.services.metrics import summarize_metrics

REQUIRED_COLUMNS = {"date", "site_id", "observed_et", "product_et"}


def validate_point_file(path: str | Path) -> dict:
    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"点尺度验证缺少字段: {', '.join(sorted(missing))}")

    global_summary = summarize_metrics(df, "observed_et", "product_et").to_dict()
    site_rows = []
    for site_id, group in df.groupby("site_id"):
        summary = summarize_metrics(group, "observed_et", "product_et").to_dict()
        summary["site_id"] = str(site_id)
        site_rows.append(summary)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    monthly = (
        df.dropna(subset=["date"])
        .assign(month=lambda x: x["date"].dt.to_period("M").astype(str))
        .groupby("month")[["observed_et", "product_et"]]
        .mean()
        .reset_index()
        .round(4)
        .to_dict(orient="records")
    )

    return {
        "scale": "point",
        "summary": global_summary,
        "by_site": site_rows,
        "monthly_series": monthly,
        "records": int(len(df)),
    }
