"""Inference helpers matching the notebook's chronological XGBoost feature set."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from config import MODELS_DIR

FEATURES = [
    "AMBIENT_TEMPERATURE", "MODULE_TEMPERATURE", "IRRADIATION", "HOUR", "MONTH",
    "DAY_OF_WEEK", "DAY_OF_YEAR", "HOUR_SIN", "HOUR_COS", "MONTH_SIN", "MONTH_COS",
    "POWER_LAG_1", "POWER_LAG_2", "POWER_LAG_4", "POWER_LAG_8",
    "POWER_ROLLING_MEAN", "POWER_ROLLING_STD",
]
TARGET = "SOLAR_POWER_KW"


def prepare_features(data: pd.DataFrame, feature_names: list[str] | None = None) -> pd.DataFrame:
    """Validate and order an already feature-engineered inference frame."""
    if not isinstance(data, pd.DataFrame):
        raise TypeError("Inference input must be a pandas DataFrame.")
    expected = list(feature_names or FEATURES)
    if expected != FEATURES:
        raise ValueError("Inference feature names and order must match the saved training pipeline.")
    if len(expected) != len(set(expected)):
        raise ValueError("Expected feature names contain duplicates.")
    missing = [name for name in expected if name not in data.columns]
    if missing:
        raise ValueError(f"Missing required model features: {missing}")
    frame = data.loc[:, expected].copy()
    for name in expected:
        frame[name] = pd.to_numeric(frame[name], errors="raise")
    if not np.isfinite(frame.to_numpy(dtype=float)).all():
        raise ValueError("Model features must contain only finite numeric values.")
    return frame


def load_feature_names(path: str | Path | None = None) -> list[str]:
    feature_path = Path(path) if path else MODELS_DIR / "features.json"
    if not feature_path.exists():
        # The checked-in module definition is the canonical fallback for this project.
        return FEATURES.copy()
    with feature_path.open(encoding="utf-8") as stream:
        names = json.load(stream)
    if not isinstance(names, list) or not all(isinstance(x, str) for x in names):
        raise ValueError("Feature file must contain a JSON list of feature names.")
    if names != FEATURES:
        raise ValueError("Saved feature definitions/order do not match the training pipeline.")
    return names


def load_model(model_path: str | Path | None = None) -> Any:
    """Load a trusted local joblib model; never downloads or retrains a model."""
    path = Path(model_path) if model_path else MODELS_DIR / "xgboost_solar_model.pkl"
    if not path.is_file():
        raise FileNotFoundError(f"Trained model file not found: {path}")
    try:
        import joblib
    except ImportError as exc:
        raise ImportError("Install joblib to load the saved solar model.") from exc
    return joblib.load(path)


def predict_one_step(model: Any, data: pd.DataFrame,
                     feature_names: list[str] | None = None) -> dict[str, Any]:
    """Predict rows whose lag features come from observed prior generation."""
    names = list(feature_names or FEATURES)
    frame = prepare_features(data, names)
    predictions = np.asarray(model.predict(frame), dtype=float).reshape(-1)
    if len(predictions) != len(frame) or not np.isfinite(predictions).all():
        raise ValueError("Model returned invalid prediction values or row count.")
    return {
        "predictions_kw": predictions.tolist(),
        "unit": "kW",
        "feature_names": names,
        "forecast_mode": "one-step-ahead using supplied observed lag features",
        "limitations": "Recursive multi-step forecasting is not implemented; it would feed prior predictions into future lag features.",
    }


def calculate_energy_from_power(timestamps: Any, power_kw: Any,
                                max_gap: str | pd.Timedelta = "30min") -> dict[str, Any]:
    """Trapezoid-integrate sampled kW readings; gaps above max_gap are excluded.

    Each accepted interval uses its actual timestamp duration. Large gaps are not
    interpolated or extrapolated and are reported in skipped_intervals.
    """
    times = pd.to_datetime(pd.Series(timestamps), errors="coerce", utc=True)
    power = pd.to_numeric(pd.Series(power_kw), errors="coerce")
    if len(times) != len(power) or len(times) < 2:
        raise ValueError("At least two aligned timestamp and power samples are required.")
    if times.isna().any() or power.isna().any() or not np.isfinite(power.to_numpy()).all():
        raise ValueError("Timestamps and power readings must be present and finite.")
    if (power < 0).any():
        raise ValueError("Power readings must be non-negative.")
    frame = pd.DataFrame({"time": times, "power": power}).sort_values("time")
    if frame.time.duplicated().any():
        raise ValueError("Duplicate timestamps must be resolved before energy integration.")
    intervals = frame.time.diff().iloc[1:]
    if (intervals <= pd.Timedelta(0)).any():
        raise ValueError("Timestamp intervals must be positive.")
    gap_limit = pd.Timedelta(max_gap)
    if gap_limit <= pd.Timedelta(0):
        raise ValueError("max_gap must be positive.")
    durations = intervals.dt.total_seconds().to_numpy() / 3600.0
    values = frame.power.to_numpy(dtype=float)
    accepted = durations <= gap_limit.total_seconds() / 3600.0
    energy = float(np.sum(((values[:-1] + values[1:]) / 2.0)[accepted] * durations[accepted]))
    return {
        "energy_kwh": energy, "unit": "kWh", "power_unit": "kW",
        "integration": "trapezoidal using actual adjacent timestamp durations",
        "accepted_intervals": int(accepted.sum()),
        "skipped_intervals": int((~accepted).sum()),
        "median_interval_minutes": float(np.median(durations) * 60.0),
        "max_gap": str(gap_limit),
        "assumptions": ["Power samples represent instantaneous AC power in kW.",
                        "Intervals longer than max_gap are excluded; no missing-interval energy is imputed."],
    }
