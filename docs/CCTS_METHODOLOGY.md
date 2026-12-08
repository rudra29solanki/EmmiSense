# EmmiSense CCTS methodology

**Implemented calculator scope:** Cement targets only. The mapping registry contains partial entity-specific extracts from current final schedules for Aluminium (including Secondary Aluminium), Cement, Chlor-Alkali, Pulp and Paper, Petrochemicals, Petroleum Refinery, and Textile. Mapping a non-Cement target is possible; its GEI calculator is not implemented. The software is a decision-support prototype, not a CCTS filing system, accredited verifier, compliance determination, or carbon-credit registry.

## Target authority and matching

The Cement records come from the final Greenhouse Gases Emission Intensity Target Rules, 2025, G.S.R. 739(E), dated 8 October 2025; the extract includes two named PPC plants and both compliance years. Additional named rows are included from the Aluminium, Chlor-Alkali, Pulp and Paper, Secondary Aluminium, Petrochemicals, Petroleum Refinery and Textile schedules. These extracts remain partial. G.S.R. 794(E) is the current source for refinery and textile; only the 2026–27 rows with a numeric target are included in this extract. Draft G.S.R. 517(E) Iron & Steel records are not computable targets.

The mapping engine requires an exact sector, entity name, optional matching state registration identifier, scheduled product, production unit and compliance year. Name normalization handles case and punctuation only. It does not use fuzzy matching. When a registration identifier is supplied, an inconsistent entity name is rejected. Missing or ambiguous rows fail closed.

## GEI boundary and calculation

BEE's Detailed Procedure for Compliance Mechanism under CCTS (listed 22 May 2026) describes GEI on a gate-to-gate basis. For the 2024–27 trajectory, the procedure states that targets use direct energy emissions and indirect energy emissions; non-energy process emissions are excluded from this trajectory basis. Cement process emissions are separately specified in the procedure for the subsequent methodology period. Accordingly, the current 2025–26 and 2026–27 Cement calculator:

```text
Applicable emissions (tCO2e) = direct energy emissions + indirect imported energy emissions
Facility GEI = applicable emissions (tCO2e) / verified equivalent product output (tonnes)
GEI difference = achieved GEI - target GEI
Signed indicative gap = (target GEI - achieved GEI) × equivalent product output
```

A positive signed gap is shown as estimated performance surplus; a negative signed gap is shown as estimated shortfall. Process emissions are accepted as a separate input for transparent reporting but are excluded from this 2024–27 GEI. Generic Scope 1 and Scope 2 totals are not accepted as a substitute for the CCTS components.

The Cement calculator requires schedule-aligned equivalent output in tonnes; the prototype does not derive equivalent output from product mix. Other registry rows retain their source units, including Petroleum Refinery's `tCO2e/MBBLS/NRGF` unit and baseline NRGF factor, but no calculator uses those records. Inputs must be declared verified and the caller must supply a methodology reference. Those declarations are not independently validated by EmmiSense.

## Adjustments and limits

The procedure's Annexure II formula includes adjustments for exported power and CCUS, while the main procedure also describes certain related exclusions. Until the treatment is resolved against the obligated entity's applicable monitoring plan and current BEE guidance, non-zero exported-power or CCUS adjustments are rejected. The software does not derive emissions from fuel/electricity activity data, emission factors, GWP values, clinker chemistry or source streams.

The output is an **indicative emissions-intensity gap** only. Certificate quantity, issuance, holdings, surrender and trading are not calculated or represented. Actual CCTS compliance depends on reporting, monitoring, verification, portal submission and the official registry process.

## Sources

- G.S.R. 739(E), final rules and Cement schedule: `data/regulatory_sources/ccts/GSR_739_E_2025-10-08.pdf`; [BEE PDF](https://beeindia.gov.in/showfile.php?lang=1&level=2&lid=501&ls_id=717).
- G.S.R. 25(E), historical amendment: `data/regulatory_sources/ccts/GSR_25_E_2026-01-13.pdf`; [eGazette PDF](https://egazette.gov.in/WriteReadData/2026/269375.pdf).
- G.S.R. 794(E), current Petroleum Refinery and Textile amendment: `data/regulatory_sources/ccts/GSR_794_E_2026-09-07.pdf`; [eGazette PDF](https://egazette.gov.in/WriteReadData/2026/276352.pdf).
- Current BEE Detailed Procedure (22 May 2026): `data/regulatory_sources/ccts/BEE_Detailed_Procedure_Compliance_2026-05-22.pdf`; [BEE PDF](https://beeindia.gov.in/showfile.php?lang=1&level=2&lid=660&ls_id=763), especially sections 3.4 and Annexure II.
- Checksums, page locators, effective dates, source statuses and sector coverage are in `data/regulatory_sources/ccts/source_register.json`.
