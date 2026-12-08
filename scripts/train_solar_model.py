"""Reproduce the original Plant 1 solar model training workflow.

This script is intentionally not run automatically. It requires the original
Kaggle CSV pair and refuses to overwrite existing model artifacts unless
--overwrite is explicitly supplied.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import sklearn
import xgboost
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from config import MODELS_DIR, PLOTS_DIR, RAW_DATA_DIR  # noqa: E402
from modules.dataset_validation import (  # noqa: E402
    GENERATION_FILE, WEATHER_FILE, validate_dataset, write_validation_report,
)
from modules.solar_forecasting import (  # noqa: E402
    FEATURES, TARGET, load_feature_names, load_model, predict_one_step, prepare_features,
)
from modules.dataset_validation import TIMESTAMP_FORMATS  # noqa: E402

DATASET_ID = "anikannal/solar-power-generation-data"
XGB_PARAMETERS = {
    "n_estimators": 500,
    "max_depth": 8,
    "learning_rate": 0.05,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "objective": "reg:squarederror",
    "random_state": 42,
    "n_jobs": -1,
}
ARTIFACTS = ("xgboost_solar_model.pkl", "features.json", "model_metadata.json", "evaluation_metrics.json")


def _read_and_preprocess(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    generation_path = data_dir / GENERATION_FILE
    weather_path = data_dir / WEATHER_FILE
    validation = validate_dataset(data_dir)
    if validation["status"] == "FAIL":
        raise ValueError("Dataset validation failed; see the validation report before training.")
    write_validation_report(validation)
    missing = [str(path) for path in (generation_path, weather_path) if not path.is_file()]
    if missing:
        raise FileNotFoundError("Required original Kaggle CSV file(s) missing: " + ", ".join(missing))
    generation = pd.read_csv(generation_path)
    weather = pd.read_csv(weather_path)
    required_generation = {"DATE_TIME", "PLANT_ID", "SOURCE_KEY", "DC_POWER", "AC_POWER", "DAILY_YIELD", "TOTAL_YIELD"}
    required_weather = {"DATE_TIME", "PLANT_ID", "SOURCE_KEY", "AMBIENT_TEMPERATURE", "MODULE_TEMPERATURE", "IRRADIATION"}
    if not required_generation.issubset(generation.columns) or not required_weather.issubset(weather.columns):
        raise ValueError("Input columns do not match the original Kaggle Plant 1 schema.")

    # Mirrors notebook cells 15–23: day-first parse, chronological sort, aggregate
    # inverter rows to plant/time sums, select the original weather fields, inner join.
    generation["DATE_TIME"] = pd.to_datetime(
        generation["DATE_TIME"], format=TIMESTAMP_FORMATS["generation"], errors="coerce")
    weather["DATE_TIME"] = pd.to_datetime(
        weather["DATE_TIME"], format=TIMESTAMP_FORMATS["weather"], errors="coerce")
    generation = generation.sort_values("DATE_TIME").reset_index(drop=True)
    weather = weather.sort_values("DATE_TIME").reset_index(drop=True)
    plant_generation = (
        generation.groupby(["DATE_TIME", "PLANT_ID"], as_index=False)
        .agg({"AC_POWER": "sum", "DC_POWER": "sum", "DAILY_YIELD": "sum"})
        .rename(columns={"AC_POWER": "SOLAR_POWER_KW", "DC_POWER": "SOLAR_DC_POWER_KW"})
    )
    weather_clean = weather[["DATE_TIME", "PLANT_ID", "AMBIENT_TEMPERATURE", "MODULE_TEMPERATURE", "IRRADIATION"]].copy()
    generation_keys = plant_generation[["DATE_TIME", "PLANT_ID"]].drop_duplicates()
    weather_keys = weather_clean[["DATE_TIME", "PLANT_ID"]].drop_duplicates()
    key_merge = generation_keys.merge(weather_keys, on=["DATE_TIME", "PLANT_ID"], how="outer", indicator=True)
    unmatched_generation = int((key_merge["_merge"] == "left_only").sum())
    unmatched_weather = int((key_merge["_merge"] == "right_only").sum())
    joined = pd.merge(plant_generation, weather_clean, on=["DATE_TIME", "PLANT_ID"], how="inner")
    joined_rows = len(joined)
    merged = joined.dropna().reset_index(drop=True)
    rows_removed_missing = joined_rows - len(merged)
    if merged.empty:
        raise ValueError("No complete rows remain after the original inner join and dropna step.")

    # Mirrors notebook cells 29–33 exactly, including building helper columns
    # that are not part of the final 17-column FEATURES list.
    frame = merged.copy()
    frame["HOUR"] = frame["DATE_TIME"].dt.hour
    frame["MINUTE"] = frame["DATE_TIME"].dt.minute
    frame["DAY"] = frame["DATE_TIME"].dt.day
    frame["MONTH"] = frame["DATE_TIME"].dt.month
    frame["DAY_OF_WEEK"] = frame["DATE_TIME"].dt.dayofweek
    frame["DAY_OF_YEAR"] = frame["DATE_TIME"].dt.dayofyear
    frame["HOUR_SIN"] = np.sin(2 * np.pi * frame["HOUR"] / 24)
    frame["HOUR_COS"] = np.cos(2 * np.pi * frame["HOUR"] / 24)
    frame["MONTH_SIN"] = np.sin(2 * np.pi * frame["MONTH"] / 12)
    frame["MONTH_COS"] = np.cos(2 * np.pi * frame["MONTH"] / 12)
    for lag in (1, 2, 4, 8):
        frame[f"POWER_LAG_{lag}"] = frame[TARGET].shift(lag)
    frame["POWER_ROLLING_MEAN"] = frame[TARGET].shift(1).rolling(window=4).mean()
    frame["POWER_ROLLING_STD"] = frame[TARGET].shift(1).rolling(window=4).std()
    rows_before_feature_drop = len(frame)
    frame = frame.dropna().reset_index(drop=True)
    rows_removed_for_features = rows_before_feature_drop - len(frame)
    if frame.empty:
        raise ValueError("No rows remain after lag and rolling feature construction.")
    x = frame.loc[:, FEATURES].copy()
    y = frame[TARGET].copy()
    split_index = int(len(frame) * 0.80)
    if split_index <= 0 or split_index >= len(frame):
        raise ValueError("Not enough valid rows for chronological 80/20 split.")
    split = {
        "method": "chronological, no shuffle",
        "train_fraction": 0.8,
        "test_fraction": 0.2,
        "split_index": split_index,
        "train_samples": split_index,
        "test_samples": len(frame) - split_index,
        "train_start": frame["DATE_TIME"].iloc[0].isoformat(),
        "train_end": frame["DATE_TIME"].iloc[split_index - 1].isoformat(),
        "test_start": frame["DATE_TIME"].iloc[split_index].isoformat(),
        "test_end": frame["DATE_TIME"].iloc[-1].isoformat(),
    }
    counts = {
        "generation_csv_rows": int(len(generation)),
        "weather_csv_rows": int(len(weather)),
        "generation_aggregated_plant_timestamp_rows": int(len(plant_generation)),
        "unmatched_generation_plant_timestamp_keys": unmatched_generation,
        "unmatched_weather_plant_timestamp_keys": unmatched_weather,
        "inner_join_rows_before_missing_value_drop": int(joined_rows),
        "joined_rows_removed_for_missing_values": int(rows_removed_missing),
        "joined_rows_after_missing_value_drop": int(len(merged)),
        "rows_removed_for_lag_feature_warmup": int(rows_removed_for_features),
        "final_feature_rows": int(len(frame)),
        "train_rows": int(split["train_samples"]),
        "test_rows": int(split["test_samples"]),
        "source_generation_date_range": {
            "start": generation["DATE_TIME"].min().isoformat(),
            "end": generation["DATE_TIME"].max().isoformat(),
        },
        "source_weather_date_range": {
            "start": weather["DATE_TIME"].min().isoformat(),
            "end": weather["DATE_TIME"].max().isoformat(),
        },
    }
    return frame, {"x": x, "y": y, "split": split, "counts": counts}


def _score(y_true: pd.Series, predictions: np.ndarray) -> dict[str, float]:
    return {
        "mae_kw": float(mean_absolute_error(y_true, predictions)),
        "rmse_kw": float(np.sqrt(mean_squared_error(y_true, predictions))),
        "r2": float(r2_score(y_true, predictions)),
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _save_visualizations(frame: pd.DataFrame, x_test: pd.DataFrame, y_test: pd.Series,
                         xgb_predictions: np.ndarray, baseline_metrics: dict[str, float],
                         xgb_metrics: dict[str, float], model: Any) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import shap

    output_dir = PLOTS_DIR / "solar_model"
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[str] = []
    dates = frame["DATE_TIME"].iloc[-len(y_test):]
    actual = y_test.to_numpy(dtype=float)
    residuals = actual - xgb_predictions

    fig, ax = plt.subplots(figsize=(13, 5))
    ax.plot(dates, actual, label="Actual", linewidth=1.2)
    ax.plot(dates, xgb_predictions, label="XGBoost predicted", linewidth=1.2)
    ax.set(title="Plant 1 solar power: held-out actual vs predicted", xlabel="Date/time", ylabel="AC power (kW)")
    ax.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    path = output_dir / "actual_vs_predicted.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    paths.append(str(path))

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].scatter(xgb_predictions, residuals, s=14, alpha=0.55)
    axes[0].axhline(0, color="black", linewidth=1)
    axes[0].set(title="Prediction residuals", xlabel="Predicted AC power (kW)", ylabel="Actual − predicted (kW)")
    axes[1].hist(residuals, bins=30, color="#2878B5", alpha=0.85)
    axes[1].set(title="Residual distribution", xlabel="Actual − predicted (kW)", ylabel="Rows")
    fig.tight_layout()
    path = output_dir / "prediction_error.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    paths.append(str(path))

    metrics = (baseline_metrics, xgb_metrics)
    names = ("Linear Regression", "XGBoost")
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, metric, title, unit in zip(
        axes, ("mae_kw", "rmse_kw", "r2"), ("MAE", "RMSE", "R²"), ("kW", "kW", "score")
    ):
        ax.bar(names, [entry[metric] for entry in metrics], color=("#607D8B", "#1B8A5A"))
        ax.set_title(title)
        ax.set_ylabel(unit)
        ax.tick_params(axis="x", rotation=20)
    fig.suptitle("Held-out model comparison")
    fig.tight_layout()
    path = output_dir / "model_comparison.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    paths.append(str(path))

    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(x_test)
    shap.summary_plot(shap_values, x_test, show=False, max_display=17)
    fig = plt.gcf()
    fig.tight_layout()
    path = output_dir / "shap_summary.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    paths.append(str(path))
    return paths


def train_and_save(data_dir: str | Path = RAW_DATA_DIR, model_dir: str | Path = MODELS_DIR,
                   overwrite: bool = False) -> dict[str, Any]:
    """Train both original estimators and save model, schema and actual metrics."""
    data_dir, model_dir = Path(data_dir), Path(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    existing = [str(model_dir / name) for name in ARTIFACTS if (model_dir / name).exists()]
    if existing and not overwrite:
        raise FileExistsError("Refusing to overwrite existing artifacts; pass --overwrite explicitly: " + ", ".join(existing))
    frame, prepared = _read_and_preprocess(data_dir)
    x, y, split = prepared["x"], prepared["y"], prepared["split"]
    idx = split["split_index"]
    x_train, x_test = x.iloc[:idx], x.iloc[idx:]
    y_train, y_test = y.iloc[:idx], y.iloc[idx:]

    baseline = Pipeline([("scaler", StandardScaler()), ("model", LinearRegression())])
    baseline.fit(x_train, y_train)
    baseline_metrics = _score(y_test, baseline.predict(x_test))
    model = XGBRegressor(**XGB_PARAMETERS)
    model.fit(x_train, y_train)
    xgb_predictions = np.asarray(model.predict(x_test), dtype=float)
    baseline_predictions = np.asarray(baseline.predict(x_test), dtype=float)
    xgb_metrics = _score(y_test, xgb_predictions)
    baseline_metrics = _score(y_test, baseline_predictions)
    inference_probe = x_test.iloc[:1].copy()
    if TARGET in inference_probe.columns:
        raise AssertionError("Held-out target was unexpectedly included in inference features.")
    data_paths = [data_dir / GENERATION_FILE, data_dir / WEATHER_FILE]
    metrics = {
        "status": "reproduced_training_run",
        "dataset_identifier": DATASET_ID,
        "training_date_utc": datetime.now(timezone.utc).isoformat(),
        "target": TARGET,
        "target_unit": "kW",
        "chronological_split": split,
        "dataset_row_counts": prepared["counts"],
        "linear_regression_baseline": baseline_metrics,
        "xgboost": xgb_metrics,
    }
    metadata = {
        "status": "trained_artifact",
        "dataset_identifier": DATASET_ID,
        "dataset_files": {p.name: {"sha256": _sha256(p), "bytes": p.stat().st_size} for p in data_paths},
        "training_date_utc": metrics["training_date_utc"],
        "model_type": "xgboost.XGBRegressor",
        "feature_names": FEATURES,
        "feature_ordering": FEATURES,
        "target_variable": TARGET,
        "target_unit": "kW",
        "train_test_split": split,
        "dataset_row_counts": prepared["counts"],
        "model_parameters": XGB_PARAMETERS,
        "evaluation_metrics": xgb_metrics,
        "baseline_metrics": baseline_metrics,
        "data_date_range": prepared["counts"]["source_generation_date_range"],
        "package_versions": {
            "python": platform.python_version(), "numpy": np.__version__,
            "pandas": pd.__version__, "scikit_learn": sklearn.__version__,
            "xgboost": xgboost.__version__,
            "joblib": importlib.metadata.version("joblib"),
            "shap": importlib.metadata.version("shap"),
            "matplotlib": importlib.metadata.version("matplotlib"),
        },
    }
    import joblib
    outputs = {
        "xgboost_solar_model.pkl": ("joblib", model),
        "features.json": ("json", FEATURES),
        "evaluation_metrics.json": ("json", metrics),
        "model_metadata.json": ("json", metadata),
    }
    # Model is trained above; write only after all metadata/metrics have been built.
    for filename, (kind, value) in outputs.items():
        target_path = model_dir / filename
        if kind == "joblib":
            temporary = target_path.with_suffix(target_path.suffix + ".tmp")
            joblib.dump(value, temporary)
            temporary.replace(target_path)
        else:
            temporary = target_path.with_suffix(target_path.suffix + ".tmp")
            temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
            temporary.replace(target_path)
    loaded_features = load_feature_names(model_dir / "features.json")
    loaded_model = load_model(model_dir / "xgboost_solar_model.pkl")
    inference_result = predict_one_step(loaded_model, inference_probe, loaded_features)
    try:
        prepare_features(inference_probe.drop(columns=[loaded_features[0]]), loaded_features)
    except ValueError as exc:
        missing_feature_check = {"passed": True, "error": str(exc)}
    else:
        raise AssertionError("Inference accepted a missing required feature.")
    inference_check = {
        "model_load_succeeded": True,
        "feature_order_matches_saved_list": loaded_features == FEATURES,
        "held_out_target_used_as_input": False,
        "sample_prediction_kw": inference_result["predictions_kw"][0],
        "prediction_python_type": type(inference_result["predictions_kw"][0]).__name__,
        "prediction_count": len(inference_result["predictions_kw"]),
        "missing_feature_rejected": missing_feature_check,
    }
    metric_path = model_dir / "evaluation_metrics.json"
    saved_metrics = json.loads(metric_path.read_text(encoding="utf-8"))
    saved_metrics["model_inference_check"] = inference_check
    metric_path.write_text(json.dumps(saved_metrics, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    metadata_path = model_dir / "model_metadata.json"
    saved_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    plots = _save_visualizations(frame, x_test, y_test, xgb_predictions,
                                 baseline_metrics, xgb_metrics, model)
    saved_metadata["visualizations"] = plots
    saved_metadata["inference_check"] = inference_check
    metadata_path.write_text(json.dumps(saved_metadata, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return {
        "metrics": saved_metrics, "metadata": saved_metadata,
        "artifact_paths": [str(model_dir / name) for name in ARTIFACTS],
        "visualization_paths": plots,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--model-dir", type=Path, default=MODELS_DIR)
    parser.add_argument("--overwrite", action="store_true", help="Allow replacement of existing model artifacts.")
    args = parser.parse_args()
    result = train_and_save(args.data_dir, args.model_dir, overwrite=args.overwrite)
    print(json.dumps({"metrics": result["metrics"], "artifacts": result["artifact_paths"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
