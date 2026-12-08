# EmmiSense solar dataset recovery guide

## Dataset to download

The original notebooks use Kaggle's **Solar Power Generation Data**, dataset identifier `anikannal/solar-power-generation-data`, published by Kaggle user **Ani Kannal**. The canonical page is [kaggle.com/datasets/anikannal/solar-power-generation-data](https://www.kaggle.com/datasets/anikannal/solar-power-generation-data).

Download the dataset archive manually from that page. For the EmmiSense Plant 1 workflow, place these two files in `data/raw/`:

1. `Plant_1_Generation_Data.csv`
2. `Plant_1_Weather_Sensor_Data.csv`

Expected paths from the project root:

```text
data/raw/Plant_1_Generation_Data.csv
data/raw/Plant_1_Weather_Sensor_Data.csv
```

The Kaggle archive contains a second pair for Plant 2. The original EmmiSense workflow specifically selects the two `Plant_1_...` files. Plant 2 is not a drop-in replacement for this restoration run.

## Download and placement

1. Open the Kaggle dataset page above and sign in if Kaggle requires it.
2. Use Kaggle's **Download** action to save the dataset archive.
3. Extract the archive locally.
4. Copy the two Plant 1 CSV files into the project's `data/raw/` directory. Keep their filenames unchanged.
5. From the project root, validate the files before training:

   ```powershell
   .\.venv\Scripts\python.exe -m modules.dataset_validation
   ```

6. Review `reports/dataset_validation_report.json`. Continue only when it reports `PASS` or when every warning is understood. Training is a separate, explicit command and is not run by dataset validation.

The recovery workflow does not download data. The notebook's optional KaggleHub download remains opt-in via `EMMISENSE_DOWNLOAD_DATA=1`; manual placement is the recommended recovery path.

## Expected schemas

The original notebook's saved `DataFrame.info()` outputs show these source columns and inferred types. The CSV itself stores values in text form; the validator checks that fields can be parsed to the expected types.

| File | Required column | Expected parsed type | Meaning / units |
| --- | --- | --- | --- |
| Generation | `DATE_TIME` | datetime | Timestamp parsed by the notebook with `dayfirst=True`. |
| Generation | `PLANT_ID` | integer-like | Plant identifier; expected Plant 1 ID is 4135001 in the saved notebook output. |
| Generation | `SOURCE_KEY` | text | Inverter/source identifier. |
| Generation | `DC_POWER` | numeric | DC power; Kaggle describes it in kW per inverter observation. |
| Generation | `AC_POWER` | numeric | AC power; Kaggle describes it in kW per inverter observation. This becomes model target after summing inverters. |
| Generation | `DAILY_YIELD` | numeric | Kaggle describes this as cumulative daily generated yield; unit is not explicitly stated in the notebook output. |
| Generation | `TOTAL_YIELD` | numeric | Cumulative inverter yield; unit is not explicitly stated in the notebook output. |
| Weather | `DATE_TIME` | datetime | Timestamp parsed by the notebook with `dayfirst=True`. |
| Weather | `PLANT_ID` | integer-like | Must match the generation plant ID. |
| Weather | `SOURCE_KEY` | text | Sensor/source identifier. The notebook does not use it in the join. |
| Weather | `AMBIENT_TEMPERATURE` | numeric | Temperature reading; the original notebook does not declare a unit. No conversion is applied. |
| Weather | `MODULE_TEMPERATURE` | numeric | Module temperature reading; the original notebook does not declare a unit. No conversion is applied. |
| Weather | `IRRADIATION` | numeric | Irradiation reading; the original notebook does not declare a unit. No conversion is applied. |

**Unit note:** The Kaggle file description explicitly labels DC and AC power in kW. The original notebook calls AC power `SOLAR_POWER_KW` and uses it as the target. It does not convert weather inputs or state their units, and it does not state explicit units for the yield columns. Do not infer or add conversions for those fields as part of restoring the original model. The model predicts a power reading in kW, not interval energy in kWh.

## Timestamp, cadence, and expected date range

- Kaggle describes observations at **15-minute intervals** for Plant 1. Generation values are originally inverter-level; multiple `SOURCE_KEY` rows can share a plant and timestamp.
- The notebook calls `pd.to_datetime(..., dayfirst=True, errors="coerce")`. It does not set a strict raw timestamp format. A value such as `15-05-2020 00:00` is an expected practical example based on that day-first parser and the dataset's documented date range; treat this specific string format as an assumption until checked against the downloaded file. The notebook's recorded parsed endpoints are `2020-05-15 00:00:00` and `2020-06-17 23:45:00`.
- Saved outputs show the generation CSV had 68,778 rows and the weather CSV had 3,182 rows. After aggregating generation, inner-joining weather on plant and timestamp, and removing missing values, the notebook recorded 3,157 joined rows and 3,149 rows after lag feature creation. Treat these as reference counts, not hard requirements; file revisions or parsing versions may differ.
- The date range and row counts above come from saved notebook outputs. They are evidence of the original run, not independent verification of the currently downloadable archive.

## Original cleaning and join

The notebook's steps are:

1. Parse both `DATE_TIME` columns with day-first parsing and coerce invalid values to missing timestamps.
2. Sort each table by timestamp.
3. Group generation by `DATE_TIME` and `PLANT_ID`, summing `AC_POWER`, `DC_POWER`, and `DAILY_YIELD`. `TOTAL_YIELD` is not included in this grouped model frame.
4. Rename the summed `AC_POWER` to `SOLAR_POWER_KW` and summed `DC_POWER` to `SOLAR_DC_POWER_KW`.
5. Select weather timestamp, plant ID, ambient temperature, module temperature, and irradiation.
6. Inner-join on exactly `DATE_TIME` and `PLANT_ID`.
7. Drop rows with missing values.
8. Build calendar/cyclic features and lag/rolling features from the chronologically ordered target; drop rows whose lag windows are incomplete.

The notebook counts exact duplicate full rows but does not remove them. The recovery validator reports duplicate source rows and duplicate inverter-time keys without editing the CSVs. Duplicate weather plant-time keys are an error because they can multiply rows during the inner join.

## Validation before training

The read-only validation utility reports:

- Required files and columns, extra columns, inferred CSV dtypes, and numeric parse problems.
- Missing values and exact duplicate rows.
- Invalid timestamps, date range, duplicate inverter/time keys, and duplicate weather join keys.
- Sampling intervals per inverter and for weather plant readings, with the observed 15-minute share.
- Join-key coverage and generation/weather records that the notebook's inner join would omit.
- Negative power/yield/irradiation values and non-finite or non-numeric measurement values.

Ambient and module temperature are only required to be numeric and finite; negative Celsius values can be physically possible, and the original data source does not provide a declared unit or physical range. The utility does not impose undocumented upper bounds on power, temperature, or irradiation. It writes a JSON report to `reports/dataset_validation_report.json` by default and does not rewrite or normalize source CSV files.

## Training outputs

After the files are present and the owner explicitly runs `scripts/train_solar_model.py`, the script is designed to write:

- `models/xgboost_solar_model.pkl`
- `models/features.json`
- `models/model_metadata.json`
- `models/evaluation_metrics.json`

It refuses to replace any of these files unless `--overwrite` is passed. Historical notebook/presentation metrics are not copied into these generated artifacts; only a real training run can populate them.
