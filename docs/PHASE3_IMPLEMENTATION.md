# EmmiSense Phase 3 implementation report

**Status date:** 19 November 2026

## Delivered

- Archived and source-checked final CCTS rules G.S.R. 739(E), G.S.R. 25(E), and G.S.R. 794(E), plus BEE's current compliance detailed procedure. Draft Iron & Steel G.S.R. 517(E) is archived and explicitly non-computable. See `data/regulatory_sources/ccts/source_register.json`.
- Created a partial, verified entity-specific target registry with 16 entity/year rows across Aluminium (including Secondary Aluminium), Cement, Chlor-Alkali, Pulp and Paper, Petrochemicals, Petroleum Refinery, and Textile. Iron & Steel is omitted because only the draft G.S.R. 517(E) was verified. No sector average is invented.
- Created strict CCTS entity/product/year mapping and an indicative Cement GEI comparison module.
- Created a PAT SEC calculation module and separate registry. The only current PAT row is anonymized historical context and cannot be mapped to a real facility.
- Extended SQLite scenario storage with additive nullable regulatory columns and kept identifiers/provenance in existing JSON metadata.
- Added separate plot functions and a modular Streamlit dashboard. The UI shows unavailable mapping explicitly and does not draw a compliance chart without a verified target.
- Added regulatory method, dictionary, and implementation documentation.

## Calculation limitations

- No CCTS certificate quantity, issuance, holdings, surrender, trading or legal compliance state is calculated.
- Facility CCTS direct/indirect energy totals and equivalent output must be supplied as verified CCTS-boundary values; EmmiSense does not derive them from activity data or emission factors.
- For the 2024–27 trajectory, the current BEE detailed procedure states direct energy plus indirect energy are in the target basis and non-energy process emissions are excluded. Process emissions are retained separately in output. Non-zero exported-power/CCUS adjustments are rejected pending source-plan treatment.
- The CCTS registry is partial. The selected Petroleum Refinery and Textile rows from current G.S.R. 794(E) are included only for 2026–27 where a numeric target is present. Full schedules and remaining entity rows still need extraction. No final Iron & Steel schedule was verified; G.S.R. 517(E) remains draft.
- PAT target rows are not yet available for identifiable designated consumers. The historical PPC example is anonymized and not compared to facilities. Actual SEC and best-in-class/sector-average values are not invented.
- Dashboard code has passed Python compilation but has not been interactively launched or visually reviewed in this environment.

## Verification

Python 3.11 environment full suite: **67 tests passed, 0 failed, 0 skipped** in the project Python 3.11 environment on 19 November 2026. Coverage includes the original emissions, solar and database tests plus CCTS mapping/calculation, PAT SEC handling and regulatory source integrity. Synthetic facility inputs are confined to tests. The dashboard source compiles, but an interactive browser/visual review was not completed; opening a local listener was denied by the desktop sandbox socket policy.



