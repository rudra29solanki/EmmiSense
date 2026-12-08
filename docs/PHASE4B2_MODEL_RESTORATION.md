# EmmiSense Phase 4B.2 — solar model restoration

**Training date:** 19 November 2026 (UTC)  
**Dataset:** `anikannal/solar-power-generation-data`  
**Status:** Trained, saved, loaded, and evaluated on the original chronological held-out partition.

## Pre-training methodology verification

Compared `CarbonSense.ipynb`, `EmmiSense.ipynb`, `scripts/train_solar_model.py`, `modules/solar_forecasting.py`, and `modules/dataset_validation.py` before training.

The restoration keeps the original Plant 1 workflow:

- Aggregate generation `AC_POWER`, `DC_POWER`, and `DAILY_YIELD` by `DATE_TIME` and `PLANT_ID`; rename AC power to target `SOLAR_POWER_KW`.
- Select the same weather inputs and inner-join by `DATE_TIME` and `PLANT_ID`.
- Build the notebook's calendar/cyclic columns, target lags 1/2/4/8 and prior-four-sample rolling mean and sample standard deviation; drop rows with incomplete lag features.
- Keep the 17 model inputs in the same order in `modules/solar_forecasting.py`.
- Split the chronologically ordered rows at `int(n * 0.80)` without shuffling.
- Fit the notebook's `StandardScaler` + `LinearRegression` baseline and original `XGBRegressor` settings, unchanged.

The validator's explicit timestamp formats match the source files. They also produce the same parsed timestamps as the notebook's `dayfirst=True` behavior. No target values are included in inference inputs.

## Dataset and preprocessing counts

| Stage | Rows / keys |
| --- | ---: |
| Generation CSV rows | 68,778 |
| Weather CSV rows | 3,182 |
| Generation rows after plant/time aggregation | 3,158 |
| Generation plant/time keys without a weather match | 1 |
| Weather plant/time keys without a generation match | 25 |
| Inner-joined rows before null removal | 3,157 |
| Joined rows removed for missing values | 0 |
| Joined rows after null removal | 3,157 |
| Rows removed for lag/rolling feature warm-up | 8 |
| Final feature rows | 3,149 |
| Chronological training rows | 2,519 |
| Chronological testing rows | 630 |

Both source files cover 2020-05-15 00:00 through 2020-06-17 23:45. The unmatched keys are retained in dataset diagnostics and excluded by the original inner join. Dataset validation remains `PASS_WITH_WARNINGS` for this expected partial join coverage, with zero errors.

## Training configuration

The XGBoost settings match the notebook: `n_estimators=500`, `max_depth=8`, `learning_rate=0.05`, `subsample=0.8`, `colsample_bytree=0.8`, `objective="reg:squarederror"`, `random_state=42`, and `n_jobs=-1`. The baseline is the notebook's `StandardScaler` and `LinearRegression` pipeline.

Environment recorded in model metadata: Python 3.11.9, NumPy 2.4.6, Pandas 3.1.1, scikit-learn 1.9.1, XGBoost 3.2.0. The two input CSV SHA-256 hashes and byte counts are also recorded in `models/model_metadata.json`.

## Actual held-out metrics

| Model | Metric | Historical presentation/notebook | This training run | Difference |
| --- | --- | ---: | ---: | ---: |
| Linear Regression | MAE (kW) | 405.63 | 405.628506 | -0.001494 |
| Linear Regression | RMSE (kW) | 640.12 | 640.120389 | +0.000389 |
| Linear Regression | R² | 0.9936 | 0.993559231 | -0.000040769 |
| XGBoost | MAE (kW) | 309.97 | 295.152087 | -14.817913 |
| XGBoost | RMSE (kW) | 588.74 | 570.878083 | -17.861917 |
| XGBoost | R² | 0.9946 | 0.994877274 | +0.000277274 |

The rounded historical results are retained as historical reference only and were not changed in the presentation. Linear Regression reproduces the historical values within rounding. XGBoost performs differently even though the source row counts, joined and feature row counts, split, feature order, and hyperparameters match. The notebooks do not record the XGBoost version, the exact original runtime/package build, or a saved model artifact. This run used XGBoost 3.2.0. A version-dependent estimator implementation/default behavior is a plausible explanation, but the original environment is not documented well enough to prove a single cause. No parameters were tuned to force a match.

## Saved artifacts

- `models/xgboost_solar_model.pkl`
- `models/features.json`
- `models/model_metadata.json`
- `models/evaluation_metrics.json`

The evaluation and metadata files include actual run timestamp, dataset identity and hashes, source and preprocessing counts, source date range, ordered features, target/unit, split boundaries and counts, both models' metrics, XGBoost parameters, runtime versions, visualization paths, and inference verification.

## Inference verification

Loaded the saved artifact using `modules.solar_forecasting.load_model`, loaded its ordered feature list, and called `predict_one_step` on the first row of the held-out test feature frame. The target `SOLAR_POWER_KW` was not present in the input frame. The model returned one finite prediction: **11,560.009765625 kW**, represented as a Python `float`. Feature ordering matched `features.json`; dropping the required `AMBIENT_TEMPERATURE` feature raised the expected missing-feature `ValueError`.

## Visualizations

Generated from actual held-out model predictions and SHAP values:

- `plots/solar_model/actual_vs_predicted.png`
- `plots/solar_model/prediction_error.png`
- `plots/solar_model/model_comparison.png`
- `plots/solar_model/shap_summary.png`

## Tests and remaining limitations

The complete existing test suite passed: **67 tests, 0 failures, 0 skips**. The run includes the saved model loading test. Model load and genuine one-step prediction were also checked explicitly after saving.

Remaining limits:

- The model is trained for the dataset's Plant 1 observations and this one historical held-out interval. It does not establish performance for other facilities, seasons, or future operating conditions.
- The inference module supports one-step-ahead predictions using supplied observed lag values; recursive multi-step forecasting is not implemented.
- The training run emitted Pandas deprecation warnings for `.dt.dayofweek` and `.dt.dayofyear`; these are the original notebook expressions and did not change the calculated features in this run.
- Dataset validation retains one warning for 1 unmatched generation key and 25 unmatched weather keys, handled by the original inner join.
- Historical XGBoost results were not reproduced exactly; the missing original package-version record prevents definitive attribution.
