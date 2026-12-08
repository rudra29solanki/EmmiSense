"""Read-only validation for the original Kaggle Plant 1 solar CSV pair."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from config import RAW_DATA_DIR, REPORTS_DIR

DATASET_ID = "anikannal/solar-power-generation-data"
GENERATION_FILE = "Plant_1_Generation_Data.csv"
WEATHER_FILE = "Plant_1_Weather_Sensor_Data.csv"
GENERATION_COLUMNS = {
    "DATE_TIME", "PLANT_ID", "SOURCE_KEY", "DC_POWER", "AC_POWER",
    "DAILY_YIELD", "TOTAL_YIELD",
}
WEATHER_COLUMNS = {
    "DATE_TIME", "PLANT_ID", "SOURCE_KEY", "AMBIENT_TEMPERATURE",
    "MODULE_TEMPERATURE", "IRRADIATION",
}
GENERATION_NUMERIC = ("PLANT_ID", "DC_POWER", "AC_POWER", "DAILY_YIELD", "TOTAL_YIELD")
WEATHER_NUMERIC = ("PLANT_ID", "AMBIENT_TEMPERATURE", "MODULE_TEMPERATURE", "IRRADIATION")
NONNEGATIVE_COLUMNS = {
    "generation": ("DC_POWER", "AC_POWER", "DAILY_YIELD", "TOTAL_YIELD"),
    "weather": ("IRRADIATION",),
}
EXPECTED_INTERVAL_MINUTES = 15
TIMESTAMP_FORMATS = {
    "generation": "%d-%m-%Y %H:%M",
    "weather": "%Y-%m-%d %H:%M:%S",
}


def _issue(report: dict[str, Any], severity: str, code: str, message: str,
           details: dict[str, Any] | None = None) -> None:
    report["issues"].append({"severity": severity, "code": code, "message": message,
                             "details": details or {}})


def _load_csv(path: Path, label: str, expected_columns: set[str],
              report: dict[str, Any]) -> pd.DataFrame | None:
    if not path.is_file():
        _issue(report, "error", f"missing_{label}_file", f"Required file not found: {path}")
        return None
    try:
        frame = pd.read_csv(path)
    except Exception as exc:  # report malformed/unreadable user files without modifying them
        _issue(report, "error", f"unreadable_{label}_file", f"Could not read {path.name}: {exc}")
        return None
    missing = sorted(expected_columns - set(frame.columns))
    extra = sorted(set(frame.columns) - expected_columns)
    report["files"][label] = {
        "path": str(path.resolve()), "rows": int(len(frame)),
        "columns": list(frame.columns), "dtypes_before_conversion": {
            str(k): str(v) for k, v in frame.dtypes.items()},
        "missing_required_columns": missing, "unexpected_columns": extra,
    }
    if missing:
        _issue(report, "error", f"missing_{label}_columns",
               f"{path.name} is missing required columns: {missing}", {"columns": missing})
    if extra:
        _issue(report, "warning", f"unexpected_{label}_columns",
               f"{path.name} has columns outside the original schema: {extra}", {"columns": extra})
    return frame


def _timestamp_check(frame: pd.DataFrame, label: str, report: dict[str, Any]) -> pd.Series | None:
    if "DATE_TIME" not in frame:
        return None
    # The two source files use different, consistent timestamp representations.
    parsed = pd.to_datetime(frame["DATE_TIME"], format=TIMESTAMP_FORMATS[label], errors="coerce")
    invalid = int(parsed.isna().sum())
    if invalid:
        _issue(report, "error", f"invalid_{label}_timestamps",
               f"{invalid} {label} DATE_TIME values could not be parsed.",
               {"examples": frame.loc[parsed.isna(), "DATE_TIME"].astype(str).head(5).tolist(),
                "expected_format": TIMESTAMP_FORMATS[label]})
    return parsed


def _numeric_checks(frame: pd.DataFrame, label: str, columns: tuple[str, ...],
                    report: dict[str, Any]) -> None:
    for column in columns:
        if column not in frame:
            continue
        converted = pd.to_numeric(frame[column], errors="coerce")
        invalid = int(converted.isna().sum())
        if invalid:
            _issue(report, "error", f"invalid_{label}_{column.lower()}",
                   f"{column} has {invalid} missing or non-numeric values after numeric parsing.",
                   {"examples": frame.loc[converted.isna(), column].astype(str).head(5).tolist()})
        nonfinite = int((converted.notna() & ~np.isfinite(converted)).sum())
        if nonfinite:
            _issue(report, "error", f"nonfinite_{label}_{column.lower()}",
                   f"{column} contains {nonfinite} non-finite values.")
        if column in NONNEGATIVE_COLUMNS[label]:
            negative = int((converted < 0).sum())
            if negative:
                _issue(report, "error", f"negative_{label}_{column.lower()}",
                       f"{column} contains {negative} negative values.",
                       {"minimum": float(converted.min())})
        if column == "PLANT_ID" and converted.notna().any():
            noninteger = int(((converted % 1) != 0).sum())
            if noninteger:
                _issue(report, "error", f"noninteger_{label}_plant_id",
                       f"PLANT_ID has {noninteger} non-integer values.")


def _interval_summary(frame: pd.DataFrame, parsed: pd.Series, label: str,
                      report: dict[str, Any]) -> dict[str, Any] | None:
    needed = {"PLANT_ID", "DATE_TIME"}
    if not needed.issubset(frame.columns) or parsed is None or parsed.isna().all():
        return None
    work = frame[["PLANT_ID"]].copy()
    work["DATE_TIME"] = parsed
    if label == "generation" and "SOURCE_KEY" in frame:
        work["SOURCE_KEY"] = frame["SOURCE_KEY"]
        group_keys = ["PLANT_ID", "SOURCE_KEY"]
    else:
        group_keys = ["PLANT_ID"]
    deltas = []
    for _, group in work.dropna(subset=["DATE_TIME"]).groupby(group_keys, dropna=False):
        ordered = group["DATE_TIME"].sort_values()
        deltas.extend(ordered.diff().dropna().dt.total_seconds().div(60).tolist())
    if not deltas:
        return None
    values = pd.Series(deltas, dtype=float)
    counts = values.value_counts()
    modal = float(counts.index[0])
    expected_count = int((values == EXPECTED_INTERVAL_MINUTES).sum())
    summary = {
        "expected_interval_minutes": EXPECTED_INTERVAL_MINUTES,
        "modal_interval_minutes": modal,
        "expected_interval_fraction": float(expected_count / len(values)),
        "interval_count": int(len(values)),
        "nonpositive_interval_count": int((values <= 0).sum()),
        "observed_interval_minutes": sorted(float(x) for x in values.unique())[:30],
    }
    if modal != EXPECTED_INTERVAL_MINUTES:
        _issue(report, "warning", f"unexpected_{label}_sampling_interval",
               f"Most common {label} interval is {modal:g} minutes; the dataset description says 15 minutes.", summary)
    return summary


def validate_dataset(data_dir: str | Path = RAW_DATA_DIR) -> dict[str, Any]:
    """Validate the two original CSV files without changing either input file."""
    folder = Path(data_dir)
    report: dict[str, Any] = {
        "dataset_identifier": DATASET_ID,
        "data_directory": str(folder.resolve()),
        "validation_is_read_only": True,
        "expected_date_range_from_notebook": {
            "start": "2020-05-15 00:00:00", "end": "2020-06-17 23:45:00"},
        "files": {}, "checks": {}, "issues": [],
    }
    generation = _load_csv(folder / GENERATION_FILE, "generation", GENERATION_COLUMNS, report)
    weather = _load_csv(folder / WEATHER_FILE, "weather", WEATHER_COLUMNS, report)
    if generation is not None:
        report["checks"]["generation_missing_values"] = {
            str(k): int(v) for k, v in generation.isna().sum().items() if v}
        if generation.isna().any().any():
            _issue(report, "warning", "generation_missing_values",
                   "Generation CSV contains missing values; the original notebook drops missing joined rows.",
                   report["checks"]["generation_missing_values"])
        exact_dupes = int(generation.duplicated().sum())
        report["checks"]["generation_exact_duplicate_rows"] = exact_dupes
        if exact_dupes:
            _issue(report, "warning", "generation_duplicate_rows",
                   f"Generation CSV has {exact_dupes} exact duplicate rows; the notebook reported duplicates but did not remove them.")
        generation_times = _timestamp_check(generation, "generation", report)
        _numeric_checks(generation, "generation", GENERATION_NUMERIC, report)
        interval = _interval_summary(generation, generation_times, "generation", report)
        if interval:
            report["checks"]["generation_sampling"] = interval
        if generation_times is not None and generation_times.notna().any():
            report["checks"]["generation_date_range"] = {
                "start": str(generation_times.min()), "end": str(generation_times.max())}
            if (generation_times.min().strftime("%Y-%m-%d %H:%M:%S") != "2020-05-15 00:00:00"
                    or generation_times.max().strftime("%Y-%m-%d %H:%M:%S") != "2020-06-17 23:45:00"):
                _issue(report, "warning", "generation_date_range_differs_from_notebook",
                       "Generation date range differs from the range recorded in the original notebook outputs.",
                       report["checks"]["generation_date_range"])
        if {"DATE_TIME", "PLANT_ID", "SOURCE_KEY"}.issubset(generation.columns):
            key_dupes = int(generation.assign(_parsed_time=generation_times)
                            .duplicated(["_parsed_time", "PLANT_ID", "SOURCE_KEY"]).sum())
            report["checks"]["generation_duplicate_inverter_timestamp_keys"] = key_dupes
            if key_dupes:
                _issue(report, "error", "generation_duplicate_inverter_keys",
                       f"Generation has {key_dupes} duplicate DATE_TIME/PLANT_ID/SOURCE_KEY keys; aggregation would double-count them.")
    if weather is not None:
        report["checks"]["weather_missing_values"] = {
            str(k): int(v) for k, v in weather.isna().sum().items() if v}
        if weather.isna().any().any():
            _issue(report, "warning", "weather_missing_values",
                   "Weather CSV contains missing values; the original notebook drops missing joined rows.",
                   report["checks"]["weather_missing_values"])
        exact_dupes = int(weather.duplicated().sum())
        report["checks"]["weather_exact_duplicate_rows"] = exact_dupes
        if exact_dupes:
            _issue(report, "warning", "weather_duplicate_rows",
                   f"Weather CSV has {exact_dupes} exact duplicate rows; the original notebook did not remove them.")
        weather_times = _timestamp_check(weather, "weather", report)
        _numeric_checks(weather, "weather", WEATHER_NUMERIC, report)
        interval = _interval_summary(weather, weather_times, "weather", report)
        if interval:
            report["checks"]["weather_sampling"] = interval
        if weather_times is not None and weather_times.notna().any():
            report["checks"]["weather_date_range"] = {
                "start": str(weather_times.min()), "end": str(weather_times.max())}
            if (weather_times.min().strftime("%Y-%m-%d %H:%M:%S") != "2020-05-15 00:00:00"
                    or weather_times.max().strftime("%Y-%m-%d %H:%M:%S") != "2020-06-17 23:45:00"):
                _issue(report, "warning", "weather_date_range_differs_from_notebook",
                       "Weather date range differs from the range recorded in the original notebook outputs.",
                       report["checks"]["weather_date_range"])
        if {"DATE_TIME", "PLANT_ID"}.issubset(weather.columns):
            keys = pd.DataFrame({"DATE_TIME": weather_times, "PLANT_ID": weather["PLANT_ID"]})
            key_dupes = int(keys.duplicated(["DATE_TIME", "PLANT_ID"]).sum())
            report["checks"]["weather_duplicate_join_keys"] = key_dupes
            if key_dupes:
                _issue(report, "error", "weather_duplicate_join_keys",
                       f"Weather has {key_dupes} duplicate DATE_TIME/PLANT_ID keys; inner joining would multiply rows.")
    if generation is not None and weather is not None and {"DATE_TIME", "PLANT_ID"}.issubset(generation.columns) and {"DATE_TIME", "PLANT_ID"}.issubset(weather.columns):
        gen_time = pd.to_datetime(generation["DATE_TIME"], format=TIMESTAMP_FORMATS["generation"], errors="coerce")
        wx_time = pd.to_datetime(weather["DATE_TIME"], format=TIMESTAMP_FORMATS["weather"], errors="coerce")
        gen_keys = set(zip(gen_time.dropna(), generation.loc[gen_time.notna(), "PLANT_ID"]))
        weather_keys = set(zip(wx_time.dropna(), weather.loc[wx_time.notna(), "PLANT_ID"]))
        shared = gen_keys & weather_keys
        report["checks"]["join_key_compatibility"] = {
            "generation_unique_plant_timestamp_keys": len(gen_keys),
            "weather_unique_plant_timestamp_keys": len(weather_keys),
            "matching_keys": len(shared),
            "generation_keys_without_weather": len(gen_keys - weather_keys),
            "weather_keys_without_generation": len(weather_keys - gen_keys),
            "join_keys": ["DATE_TIME", "PLANT_ID"],
            "join_type_in_original_notebook": "inner",
        }
        if not shared:
            _issue(report, "error", "no_compatible_join_keys", "No timestamp/plant keys match between the files.")
        elif gen_keys - weather_keys:
            _issue(report, "warning", "partial_join_key_coverage",
                   "Some generation timestamp/plant keys have no weather match and will be omitted by the notebook's inner join.",
                   report["checks"]["join_key_compatibility"])
    errors = sum(issue["severity"] == "error" for issue in report["issues"])
    warnings = sum(issue["severity"] == "warning" for issue in report["issues"])
    report["status"] = "FAIL" if errors else ("PASS_WITH_WARNINGS" if warnings else "PASS")
    report["error_count"] = errors
    report["warning_count"] = warnings
    return report


def write_validation_report(report: dict[str, Any], output_path: str | Path | None = None) -> Path:
    """Write the JSON report; raw CSV inputs are never opened for writing."""
    path = Path(output_path) if output_path else REPORTS_DIR / "dataset_validation_report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=RAW_DATA_DIR,
                        help=f"Directory containing the two original CSVs (default: {RAW_DATA_DIR})")
    parser.add_argument("--report", type=Path, default=None,
                        help="JSON report path (default: reports/dataset_validation_report.json)")
    args = parser.parse_args()
    report = validate_dataset(args.data_dir)
    destination = write_validation_report(report, args.report)
    print(json.dumps({"status": report["status"], "errors": report["error_count"],
                      "warnings": report["warning_count"], "report": str(destination)}, indent=2))
    return 1 if report["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
