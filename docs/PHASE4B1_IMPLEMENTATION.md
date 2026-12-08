# EmmiSense Phase 4B.1 implementation report

**Status:** Recovery workflow prepared; no dataset download or model training performed.

## Exact dataset requirements

- **Dataset:** Solar Power Generation Data
- **Identifier:** `anikannal/solar-power-generation-data`
- **Author/uploader:** Ani Kannal
- **URL:** https://www.kaggle.com/datasets/anikannal/solar-power-generation-data
- **Required files:** `Plant_1_Generation_Data.csv` and `Plant_1_Weather_Sensor_Data.csv`
- **Recommended location:** `data/raw/`
- **Join:** inner join on `DATE_TIME`, `PLANT_ID`; source generation rows are aggregated by those keys first.
- **Target:** aggregated `AC_POWER`, renamed `SOLAR_POWER_KW`, in kW.
- **Recorded range:** 15 May 2020 00:00 through 17 June 2020 23:45. Notebook outputs show nominal 15-minute readings.

The full field schema, types, data-cleaning steps, unit caveats, manual download steps, and validation command are in `docs/SOLAR_DATASET_RECOVERY.md`. Kaggle's dataset page explicitly labels AC/DC power in kW and describes the Plant 1 cadence. Temperature, irradiation, and cumulative yield units are not declared by the original notebook, so the guide preserves the raw numerical values without inventing conversions.

## Files created

- `docs/SOLAR_DATASET_RECOVERY.md` — manual recovery and schema guide.
- `modules/dataset_validation.py` — read-only CSV/schema/timestamp/duplicate/cadence/join/value checks and JSON report generation.
- `scripts/train_solar_model.py` — explicit training pipeline matching the original chronological preprocessing, feature order, 80/20 split, Linear Regression baseline, and XGBoost parameters. It saves model, features, metadata, and actual evaluation metrics, and refuses to overwrite existing artifacts unless `--overwrite` is used.

## Availability and execution status

- `data/raw/` and `data/processed/` contain no source CSV datasets at audit time.
- `models/` contains no model artifacts. No metadata or evaluation artifact was created.
- The validation utility can write `reports/dataset_validation_report.json`; it has not been run against the absent source files in this preparation phase.
- The training script has not been executed. No model was trained, no predictions were produced, and no existing result was modified.

## Historical results (not reproduced)

Values in the supplied project presentation and saved notebook outputs are retained only as previously reported historical results:

| Model | MAE | RMSE | R² |
| --- | ---: | ---: | ---: |
| Linear Regression | 405.63 kW | 640.12 kW | 0.9936 |
| XGBoost | 309.97 kW | 588.74 kW | 0.9946 |

These rounded figures agree with the EmmiSense notebook's saved outputs. They have not been reproduced from the source files in this workspace and are not written into the new model metadata or evaluation file.

## Discrepancies and assumptions

- `CarbonSense.ipynb` downloads the Kaggle dataset directly in its acquisition cell. `EmmiSense.ipynb` prefers local files and only permits KaggleHub download when `EMMISENSE_DOWNLOAD_DATA=1`. The new recovery guide follows the safer local/manual path and does not download data.
- The original notebooks document columns and numerical dtypes but do not declare units for weather inputs or yield fields. The Kaggle page names AC/DC power in kW; other units remain explicitly unspecified.
- Timestamp examples and `dayfirst=True` document the expected parsing convention. The saved outputs establish the observed date range, not a guaranteed range for every copy of the dataset.
- The new validator flags exact duplicate generation rows but does not delete them, matching the notebook's behavior of counting without dropping duplicates. It treats duplicate plant-time-source inverter keys and duplicate weather plant-time join keys as unsafe.
- The training script preserves notebook feature construction and hyperparameters. It adds checks, data-file hashes, package versions, a training timestamp, and an overwrite guard for reproducibility; these additions do not change the estimator architecture or split.
- The notebook trained the model and baseline in memory and its later cells saved model/features if absent. It did not save a model metadata artifact or JSON evaluation file. The new script prepares these outputs, with results populated only after an actual run.

## Remaining user actions

1. Download the original dataset manually from the Kaggle page.
2. Place both Plant 1 CSV files under `data/raw/` without renaming them.
3. Run `python -m modules.dataset_validation` and review the generated JSON report.
4. When ready to perform a real training run, explicitly run `python scripts/train_solar_model.py`. Existing model files require the explicit `--overwrite` option before replacement.
