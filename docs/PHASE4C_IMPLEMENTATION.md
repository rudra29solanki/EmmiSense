# EmmiSense Phase 4C — Streamlit dashboard integration

**Status date:** 19 November 2026

## Application structure

- `app.py` is the Streamlit entry point and declares sidebar navigation with seven pages.
- `pages/` contains Overview, Facility Inputs, Solar Forecasting, Emissions Analysis, CCTS Compliance, BEE PAT Benchmarking, and Scenario History.
- `components/` contains shared branding, session-state/scenario assembly, and solar model-input/explanation helpers.
- `.streamlit/config.toml` defines the restrained navy/green/blue application theme.
- Existing calculation modules remain the source of emissions, solar inference, CCTS mapping/calculation, PAT SEC, and SQLite persistence. The only domain module change is an additive SQLite schema extension for user-operational fields and `predicted_solar_kw`; existing columns and rows are retained.

## Pages and module integrations

1. **Overview** — project introduction and system readiness, CCTS registry row count, eligible PAT facility benchmark count, saved-scenario count, and recent saved scenarios. No facility emissions or other demo values are shown.
2. **Facility Inputs** — facility identity, sector/subsector, product, registration identifier, production and units, reporting/compliance years, fuel, electricity, solar capacity, and renewable generation. Negative values are rejected by widgets; a supplied production quantity must be positive.
3. **Solar Forecasting** — loads the saved `XGBRegressor`, feature list, metadata, and metrics. One-step inference requires three user-entered weather fields, eight measured AC-power observations at the expected 15-minute cadence, and a forecast timestamp exactly 15 minutes after the latest observed power timestamp. No weather-only or recursive prediction is made. Actual-versus-predicted, residual, model comparison, and SHAP plots are labelled as the offline held-out evaluation set. Local SHAP contributions are shown for an explicitly submitted one-step forecast.
4. **Emissions Analysis** — calls `modules.emissions`. Scope calculations require operational inputs and factors. Verified-factor mode requires a factor and citation from the user; EmmiSense does not independently validate that citation. Illustrative mode is explicit and prominently labelled, and uses only the registry's illustrative grid value. Fuel factors are not supplied by the project. Missing inputs/factors produce unavailable messages. GEI intensity is shown only when both Scope totals and positive production exist.
5. **CCTS Compliance** — calls the exact entity/product/unit/year mapper and existing CCTS calculator. It shows mapping status, schedule target and source when present. The current calculator supports Cement only; other mapped sector targets are not run through the Cement formula. Unlisted entities, product/unit mismatches, unverified targets, unsupported years, and insufficient information remain distinct statuses. No obligation is inferred from sector alone and no certificate quantity/legal compliance state is shown.
6. **BEE PAT Benchmarking** — calls `calculate_pat_benchmark`; shows facility SEC and exact designated-consumer/cycle status. Baseline/target/actual SEC remain blank unless the existing registry has an exact supported row. No PAT value is combined with CCTS GEI.
7. **Scenario History** — saves current session values to the configured SQLite database, lists saved records, and compares two selected scenarios. New numeric fields store solar power in kW, electricity and renewable generation in kWh, fuel consumption with its unit in metadata, and solar capacity in kW. Comparison suppresses unit-incompatible metrics through the database module. Saving is explicit; no records are deleted.

## Model verification

Phase 4B.2 artifacts were loaded and cross-checked against ordered features in `modules/solar_forecasting.py`. The saved model reports held-out MAE 295.1521 kW, RMSE 570.8781 kW, and R² 0.9948773. The page separately retains prior historical presentation metrics and does not relabel offline held-out outputs as live forecasts.

A real Plant 1 held-out feature row was passed through the saved model in the new integration tests; the target column was excluded from inputs. One-step helper tests verify lag order and rolling calculations. Per-input SHAP explanation is computed only when a one-step prediction is explicitly submitted.

## Database behavior

No prior `database/emmisense.db` was present during the Phase 4C audit. `modules/database.py` adds new columns to existing databases using additive `ALTER TABLE` operations and retains legacy fields/records. New scenario data is stored as SQLite numeric values where applicable; identifiers, source details, units, and full result objects remain in JSON metadata.

## Verification performed

- Python compilation completed for `app.py`, all seven page scripts, shared components, and modules.
- Added four integration tests covering saved-model inference with real held-out input data, model feature ordering/missing-feature handling, one-step feature construction, and scenario payload persistence in a temporary database.
- Full test suite: **71 passed, 0 failed, 0 skipped**.
- Streamlit version: 1.67.0. API signatures for `st.navigation`, `st.Page`, nullable `st.number_input`, and horizontal `st.bar_chart` were confirmed in the installed environment.
- Interactive startup/navigation was not verified. Streamlit `AppTest` did not complete in the desktop sandbox, and a local health request to `127.0.0.1:8765` was explicitly denied by Windows socket policy (“attempt to access a socket in a way forbidden by its access permissions”). The server was stopped; no successful interactive launch is claimed.

## Run locally on Windows

From the project root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If Windows Firewall prompts for local access, allow the local Streamlit process on the private network/profile needed for your machine, then open the local URL printed by Streamlit (normally `http://localhost:8501`). The dashboard requires the dependencies from `requirements.txt` and the existing Phase 4B.2 model files under `models/`.

## Known limits

- Emissions factors bundled with the project are illustrative or unavailable. User-entered factors and source references are not independently verified.
- Solar one-step predictions rely on user-entered weather data and eight recent measured AC-power values; no live plant telemetry integration or recursive forecast exists.
- The CCTS registry is a partial entity-specific extract; the implemented CCTS calculator is Cement-only and indicative.
- PAT's included historical sample is anonymized and ineligible for facility mapping; no sector average/best-in-class value is represented.
- Browser-level navigation and widget interactions still need confirmation on a Windows machine where local socket access is allowed.
