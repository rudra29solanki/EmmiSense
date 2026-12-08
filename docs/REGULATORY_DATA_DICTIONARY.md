# Regulatory data dictionary

## CCTS registry

File: `data/benchmarks/ccts_targets.json`. One row is one entity, product, compliance-year and notification version.

| Field | Meaning |
| --- | --- |
| `record_id` | Stable local identifier for the target row/version. |
| `sector`, `subsector` | Gazette sector and schedule product group. |
| `entity_name`, `entity_registration_identifier` | Listed obligated entity/site and state registration ID where published. |
| `product` | Scheduled equivalent product label. |
| `target_gei`, `gei_unit` | Notified year-specific GEI target and unit. |
| `baseline_year`, `baseline_gei`, `baseline_equivalent_product_output` | Gazette baseline data where present. |
| `compliance_year`, `applicable_production_unit` | Target year and schedule output unit. |
| `equivalent_product_methodology_reference` | Applicable procedure and schedule locator. |
| `notification_number`, `notification_date`, `effective_date` | Source version dates and identifier. |
| `source_document`, `source_url`, `source_locator` | Archived file, official URL and page/row locator. |
| `verification_status` | `officially_notified_verified` is the only status currently computable. Draft and unverified rows are never loaded as targets. |
| `supersedes_record_id` | Explicit earlier row replaced by this version, when applicable. |
| `normalization_parameters` | Optional source-specific factors (for example, the refinery NRGF baseline factor) retained without applying an unverified conversion. |

The registry is a verified partial extract. Absence means target unavailable, not non-obligation.

## PAT registry

File: `data/benchmarks/bee_pat_benchmarks.json`. PAT fields (`baseline_sec`, `target_sec`, `actual_sec`, `sec_unit`, `energy_type`, `pat_cycle`) are separate from CCTS fields. `designated_consumer` must identify the applicable BEE DC. `mapping_eligible` is false for anonymized rows. `verification_status` distinguishes officially published historical information from verified current facility targets.

## Calculation result statuses

### CCTS mapping

`VERIFIED_MATCH`, `MULTIPLE_MATCHES`, `ENTITY_NOT_FOUND`, `PRODUCT_MISMATCH`, `YEAR_NOT_APPLICABLE`, `TARGET_NOT_VERIFIED`, `INSUFFICIENT_INFORMATION`, `TARGET_UNAVAILABLE`.

### PAT comparison

`BENCHMARK_AVAILABLE`, `HISTORICAL_CONTEXT_ONLY`, `TARGET_UNAVAILABLE`, `BASELINE_UNAVAILABLE`, `PAT_CYCLE_UNAVAILABLE`, `YEAR_NOT_APPLICABLE`, `UNIT_MISMATCH`, `SOURCE_UNVERIFIED`, `UNSUPPORTED_SECTOR`, `MULTIPLE_BENCHMARKS`, `INVALID_INPUT`.

## Scenario database

SQLite stores common numeric values in typed nullable columns, including Scope emissions, facility GEI, CCTS target/difference/gap, production quantity and PAT SEC/baseline/target/gap. Facility identifier, sector/product, reporting year, unit names, mapping status, cycle, source URLs and calculation detail are retained in `metadata_json`. Existing columns and rows are retained; new columns are additive. Scenario deltas are computed only for matching regulatory units when unit metadata is supplied.
