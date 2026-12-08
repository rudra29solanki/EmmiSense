# EmmiSense Phase 4 integration plan

**Audit date:** 19 November 2026  
**Phase:** 4A — integration audit only

## Existing project state

- `app.py` is a thin launcher for `modules.regulatory_dashboard.run()`.
- `modules/regulatory_dashboard.py` currently implements one Streamlit workflow for facility inputs, exact CCTS mapping, PAT SEC calculation, persistence, and a limited saved-scenario comparison. It is not yet the seven-page application described in the Phase 4 brief.
- Existing reusable components are available for emissions (`modules/emissions.py`), one-step solar inference and energy integration (`modules/solar_forecasting.py`), SQLite persistence (`modules/database.py`), CCTS mapping/calculation, PAT SEC, and regulatory plots.
- `config.py` resolves project paths from the checkout and prepares the standard directories. The default database is `database/emmisense.db`.
- `EmmiSense.ipynb` has 76 cells and preserves the project workflow. It documents local-first discovery of the Kaggle Solar Power Generation Data files and only downloads if `EMMISENSE_DOWNLOAD_DATA=1`. The original training sequence uses chronological 80/20 split and an `XGBRegressor` configured with 500 estimators, depth 8, learning rate 0.05, subsample/column sample 0.8, squared-error objective and random state 42.
- No dataset files were found under `data/raw` or `data/processed`; no model files were found under `models`; no existing SQLite database or reports were found under `database` or `reports`. Notebook cells 71–72 save an XGBoost pickle and ordered feature list only when those files do not already exist; there is no model metadata artifact. Notebook outputs record historical metrics (XGBoost MAE 309.9732, RMSE 588.7401 and R² 0.99455 on its saved chronological split), but those outputs cannot substitute for the missing model or data.
- Phase 2 and 3 documentation describes a module-based architecture and known limitations. The regulatory engine is deliberately partial and non-certifying. It only calculates the currently implemented CCTS case and must not be generalized to every sector or treated as a legal compliance decision.
- The project test suite currently has 67 passing tests in the project Python 3.11 environment.

## Integration gaps and risks

1. **Solar restoration is data-gated.** The notebook specifies two original Kaggle CSVs: `Plant_1_Generation_Data.csv` and `Plant_1_Weather_Sensor_Data.csv`. They are not present locally. Training cannot reproduce the original model without those files. Preserve the existing notebook methodology and build a deterministic, opt-in training/save pipeline; do not train on synthetic data or substitute archived notebook outputs.
2. **Forecast interface is not yet user-facing.** Current inference accepts a feature-engineered DataFrame with observed power lags. The UI must make that one-step limitation explicit, keep actual observations separate from model predictions, and suppress model-specific metrics/SHAP panels until a real artifact and matching metadata exist.
3. **Facility inputs and metrics are disconnected.** The current dashboard takes verified CCTS boundary emissions and optional Scope totals directly, and has no shared operational scenario object that can safely drive emissions, solar, CCTS, PAT, database, and reporting. Build orchestration around existing functions rather than duplicating their formulas.
4. **Emission-factor provenance constrains outputs.** The checked-in grid factor is illustrative and fuel factors are unavailable. Any facility emissions workflow must require explicit factor values/provenance or mark outputs illustrative; it must not imply verified results from the illustrative factor.
5. **Regulatory coverage is partial.** Target availability is entity/product/year-specific. Mapping failures must remain unavailable/unknown, not non-obligated or compliant. PAT stays a separate SEC comparison and the current anonymized historical row cannot serve as an entity benchmark.
6. **Scenario comparison needs domain checks.** Database functions exist, but comparison needs consistent units and operational fields, not just regulatory values. Preserve existing rows and extend schema additively only if necessary.
7. **PDF reporting is new.** Add a report module that accepts an already-calculated scenario/result bundle, renders only supported fields, attaches provenance/assumptions, and remains testable without dashboard execution. Confirm a PDF library dependency before choosing an implementation.
8. **Windows interactive verification has a known constraint.** Previous local dashboard health checks were blocked by the desktop sandbox socket policy. Phase 4 must distinguish successful AppTest/module-level coverage from a real browser launch; document any socket restriction instead of claiming interactive success.

## Proposed subphase sequence

| Subphase | Planned work | Exit evidence |
| --- | --- | --- |
| 4A | Complete this audit and confirm implementation boundaries. | This plan and findings report. |
| 4B | Add a reproducible training/save pipeline matching the notebook preprocessing, feature ordering, chronological split and XGBoost settings. Save the model, feature list, metadata, metrics and configuration atomically; refuse to overwrite a valid artifact. Run it only when the original CSVs are supplied. | Pipeline tests; artifact/metadata integrity check if source data is available; explicit missing-data report otherwise. |
| 4C | Refactor the dashboard into the seven requested pages, retaining existing domain functions and regulatory cautions. Implement unavailable states for missing model/data/factors. | Page and workflow tests, plus actual Windows app execution if sandbox permits. |
| 4D | Introduce a shared scenario calculation/orchestration layer and compare saved baseline/improved scenarios using the existing modules. Keep comparable units and unavailable values explicit. | End-to-end scenario comparison tests including persistence. |
| 4E | Create the PDF report generator and dashboard download using the same scenario result bundle. | PDF structure/content tests and generated file smoke test. |
| 4F | Add integration tests across inputs, emissions, mapping, CCTS, PAT, database, comparison and PDF. Run all existing and new tests. | Full test report; dashboard execution limitations stated precisely. |
| 4G | Document architecture, pages, operation, model/data restoration steps, tests and limitations. | Phase 4 implementation report. |

## Solar workflow restoration requirements

Required local files are the original Kaggle dataset's `Plant_1_Generation_Data.csv` and `Plant_1_Weather_Sensor_Data.csv`, placed under `data/raw/` (or a directory explicitly selected by configuration). Expected fields include generation timestamp, plant ID, AC/DC power and weather timestamp, plant ID, ambient temperature, module temperature and irradiation. The notebook aggregates generation by timestamp/plant, inner-joins weather data, constructs calendar/cyclic and prior-power lag/rolling features, drops rows with unavailable lag windows, uses the first 80% of chronological rows for training, and evaluates on the final 20%.

The expected saved inference artifact is `models/xgboost_solar_model.pkl`, with ordered `models/features.json`. Phase 4B should add versioned metadata containing the exact feature schema, target/unit, preprocessing/version, data file hashes, training configuration, split details, evaluation metrics, package versions and creation timestamp. A run should fail clearly when either original CSV is missing, and must not replace an existing valid artifact without an explicit overwrite option.

## Decisions held for implementation

- No model will be trained until the real source CSVs are available.
- Existing CCTS/PAT formulas and registries will remain the authority; this phase will not broaden them.
- CarbonSense notebooks will remain untouched.
- New dashboard outputs will identify whether values are measured/user-entered, calculated from cited factors, estimated, or illustrative.
- Existing database records will be preserved; schema migrations must be additive and covered by migration tests.

