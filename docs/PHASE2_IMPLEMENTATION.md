# EmmiSense Phase 2 implementation

## Files and architecture

`config.py` defines paths relative to this checkout and creates the standard data, model, plot, report, database, and compatibility output directories. Reusable code is under `modules/`: emissions calculations, solar inference and time-series energy integration, and SQLite scenario persistence. `EmmiSense.ipynb` is the updated demonstration notebook; `CarbonSense.ipynb` remains the original. `CarbonSense_backup_phase1.ipynb` is the untouched Phase 1 checkpoint.

No Git repository was present, so a Git checkpoint could not be created. The workspace contained no local dataset or saved model artifact when Phase 2 began.

## Emissions and units

Scope 1 and Scope 2 functions validate required values, finite non-negative inputs, and compatible factor-denominator units. Emissions are returned in kg CO2e, with a helper for kg CO2e to t CO2e conversion. The combined calculation takes already calculated scope totals and does not subtract offsets.

`data/benchmarks/emission_factors.json` records the old 0.70 kg CO2e/kWh notebook value as `illustrative_unverified`, with no source URL and `available_for_compliance: false`. Fuel factors are unavailable. No official factor was verified or invented for this phase. Calculations can accept a user supplied factor, but the result does not certify that factor's provenance or applicability.

## Solar model inference and energy

The feature names and order in `modules/solar_forecasting.py` match notebook cells 27–34. Inference validates the named, numeric, finite feature columns before prediction and returns a structured result. The trained artifact is expected at `models/xgboost_solar_model.pkl`, with `models/features.json` as an optional consistency check. No artifact was present, so model loading and project-model predictions remain unverified. The model and original training procedure/metrics were not changed.

The current model is suitable for one-step-ahead prediction when observed lag values are supplied. Recursive multi-step prediction, where earlier predictions feed later lag features, is not implemented.

`calculate_energy_from_power` integrates kW samples by the trapezoidal rule over actual adjacent timestamp durations. Intervals exceeding `max_gap` are excluded and counted rather than interpolated. Duplicate timestamps, missing/non-finite values, negative power, and invalid intervals are rejected. This assumes the Kaggle `AC_POWER` field is kW. The former fixed 0.25 h multiplier represented the dataset's nominal 15-minute sampling only; it is no longer applied blindly.

## Database

`modules/database.py` creates `database/emmisense.db` with a typed `scenarios` table: IDs and timestamps, named REAL numeric columns, and JSON metadata. NumPy scalars are converted to Python values; non-finite optional numbers become SQL NULL. The module includes create, save, history, individual retrieval, and pairwise comparison functions. No prior database file was present to migrate or preserve.

## Notebook and data acquisition

The updated notebook resolves project paths through `config.py`. Dataset discovery checks local `data/raw` content first. KaggleHub acquisition is opt-in with `EMMISENSE_DOWNLOAD_DATA=1`; the notebook does not request credentials or download data automatically. The original notebook is not modified.

## Tests performed

See the Phase 2 test run reported at completion. Tests use synthetic factors and model doubles, clearly confined to test code. They do not represent official regulatory data. No full notebook execution or Kaggle download was performed.

## Remaining limitations

- The project-trained XGBoost model is missing from the workspace, so real artifact loading/inference could not be confirmed.
- The dataset is missing, so no fresh model evaluation or model-based forecast test was possible.
- Emission factors still require source review before being used for formal reporting.
- The integration notebook preserves the recorded metrics as saved outputs; those are not a newly reproduced run.
- The scenario database module starts a new database. There was no existing database file in the supplied project directory to migrate.
- PAT and CCTS implementation is intentionally outside Phase 2.
