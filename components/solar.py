"""Solar model loading, explicit one-step input construction, and SHAP explanation."""
from __future__ import annotations

import json
import math
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from config import MODELS_DIR, PLOTS_DIR
from modules.solar_forecasting import FEATURES, load_feature_names, load_model, predict_one_step


@st.cache_resource(show_spinner="Loading saved solar model…")
def load_solar_assets() -> tuple[Any, dict[str, Any], dict[str, Any], list[str]]:
    model = load_model(MODELS_DIR / "xgboost_solar_model.pkl")
    metadata = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))
    metrics = json.loads((MODELS_DIR / "evaluation_metrics.json").read_text(encoding="utf-8"))
    names = load_feature_names(MODELS_DIR / "features.json")
    if names != FEATURES or metadata.get("feature_ordering") != FEATURES:
        raise ValueError("Saved feature metadata does not match the inference feature order.")
    return model, metadata, metrics, names


def build_one_step_frame(forecast_at: datetime, ambient_temperature: float,
                         module_temperature: float, irradiation: float,
                         observed_power_chronological: list[float]) -> pd.DataFrame:
    """Build model inputs from weather plus eight real prior AC-power observations."""
    if len(observed_power_chronological) != 8:
        raise ValueError("Exactly eight observed power readings are required for lag features.")
    values = [float(v) for v in observed_power_chronological]
    if not all(math.isfinite(v) and v >= 0 for v in values):
        raise ValueError("Observed power readings must be finite non-negative kW values.")
    if any(not math.isfinite(float(v)) for v in (ambient_temperature, module_temperature, irradiation)):
        raise ValueError("Weather readings must be finite numbers.")
    if irradiation < 0:
        raise ValueError("Irradiation must be non-negative.")
    hour, month = forecast_at.hour, forecast_at.month
    row = {
        "AMBIENT_TEMPERATURE": float(ambient_temperature),
        "MODULE_TEMPERATURE": float(module_temperature),
        "IRRADIATION": float(irradiation),
        "HOUR": hour, "MONTH": month,
        "DAY_OF_WEEK": forecast_at.weekday(), "DAY_OF_YEAR": forecast_at.timetuple().tm_yday,
        "HOUR_SIN": math.sin(2 * math.pi * hour / 24),
        "HOUR_COS": math.cos(2 * math.pi * hour / 24),
        "MONTH_SIN": math.sin(2 * math.pi * month / 12),
        "MONTH_COS": math.cos(2 * math.pi * month / 12),
        "POWER_LAG_1": values[-1], "POWER_LAG_2": values[-2],
        "POWER_LAG_4": values[-4], "POWER_LAG_8": values[-8],
        "POWER_ROLLING_MEAN": float(np.mean(values[-4:])),
        "POWER_ROLLING_STD": float(np.std(values[-4:], ddof=1)),
    }
    return pd.DataFrame([row], columns=FEATURES)


def forecast_one_step(model: Any, features: pd.DataFrame, names: list[str]) -> dict[str, Any]:
    result = predict_one_step(model, features, names)
    return {"prediction_kw": result["predictions_kw"][0], "feature_names": result["feature_names"],
            "forecast_mode": result["forecast_mode"], "limitations": result["limitations"]}


def load_evaluation_plot(name: str) -> Path | None:
    if name not in {"actual_vs_predicted.png", "prediction_error.png", "model_comparison.png", "shap_summary.png"}:
        raise ValueError("Unsupported evaluation plot.")
    path = PLOTS_DIR / "solar_model" / name
    return path if path.is_file() else None


def local_shap_contributions(model: Any, features: pd.DataFrame) -> tuple[float, pd.Series]:
    import shap
    explainer = shap.TreeExplainer(model)
    values = np.asarray(explainer.shap_values(features), dtype=float).reshape(-1)
    base = explainer.expected_value
    base_value = float(np.asarray(base).reshape(-1)[0])
    return base_value, pd.Series(values, index=features.columns, name="SHAP contribution (kW)")
