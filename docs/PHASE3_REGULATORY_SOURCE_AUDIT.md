# Phase 3 regulatory source audit

**Initial research checked:** 18 November 2026. **Primary-source verification updated:** 19 November 2026. The source audit began as research only; Phase 3A/3B have now added a partial verified entity-specific registry, documented in `data/benchmarks/ccts_targets.json`.

## Executive findings

1. CCTS compliance targets are notified for named obligated entities and equivalent products in Gazette schedules. They are not generic sector-average limits for every company in a sector. Facility matching must include the plant/entity name, registration number, sector/subsector, product, schedule version, and compliance year.
2. The notified schedules use a 2023–24 baseline and target columns for FY 2025–26 and FY 2026–27, with target GEI expressed as tCO2e per tonne of equivalent product. Product boundaries and equivalence are schedule/entity-specific; a generic annual-production-in-tonnes field is not sufficient to claim a valid regulatory GEI comparison.
3. The named Iron and Steel item on BEE's CCTS page is **draft** G.S.R. 517(E), not a final target notification. Its own text invites comments. No final Iron and Steel target notification was located in the official sources reviewed by the check date.
4. G.S.R. 794(E) has now been retrieved from the direct official eGazette URL and verified against its title, notification number, date, substitution clauses, and revised Petroleum Refinery and Textile schedule sections. It is effective from eGazette publication on 21 September 2026. Revised refinery/textile rows remain unloaded until row-level extraction and checking is completed.
5. PAT publishes designated-consumer cycle targets and SEC methods, plus aggregate outcomes. SEC is an energy-per-output metric, not GEI. The official material reviewed does not establish a standardized, current sector average or best-in-class SEC value across comparable plants.

## CCTS source inventory and rules that constrain implementation

| Source | Status and what it establishes | Official source |
| --- | --- | --- |
| Carbon Credit Trading Scheme, 2023, S.O. 2825(E), 28 June 2023; amendments include S.O. 5369(E), 19 October 2023 | Parent Indian Carbon Market scheme. The BEE administrator page explains the compliance and offset mechanisms and that government specifies obligated entities. | [BEE Carbon Market](https://beeindia.gov.in/show_content.php?lang=1&level=1&lid=294&ls_id=189) |
| Detailed Procedure for Compliance Mechanism under CCTS | Official operational method. Obligated entities are determined by Central Government; GEI uses a defined boundary, specified gases/GWP, entity-specific baseline and trajectory, equivalent product, verification, and detailed procedures. BEE's current Carbon Market documents list this procedure; use this current listing and archive the version used with any target data. | [Current BEE Carbon Market documents](https://beeindia.gov.in/show_content.php?level=1&lid=294&ls_id=189) · [BEE detailed procedure PDF](https://beeindia.gov.in/WriteReadData/RTF1984/RTF-PDF-d9cc8e301df47417_1776057016.pdf) · [earlier BEE PDF](https://beeindia.gov.in/sites/default/files/2024-07/Detailed%20Procedure%20for%20Compliance%20Procedure%20under%20CCTS.pdf) |
| G.S.R. 739(E), 8 October 2025, Greenhouse Gases Emission Intensity Target Rules, 2025 | Final rules. Schedule notified Aluminium, Cement, Chlor-Alkali, and Pulp & Paper obligations. Schedule provides named entities/registration numbers, 2023–24 baseline output and GEI, and FY 2025–26/FY 2026–27 target columns. Generic target unit is tCO2e/tonne equivalent product. | [BEE-hosted Gazette PDF](https://beeindia.gov.in/showfile.php?lang=1&level=2&lid=501&ls_id=717); [BEE CCTS listing](https://beeindia.gov.in/show_content.php?lang=1&level=1&lid=294&ls_id=116) |
| G.S.R. 25(E), 13 January 2026, Greenhouse Gases Emission Intensity Target (Amendment) Rules, 2025 | Final amendment adding Secondary Aluminium, Petroleum Refinery, Petrochemicals, and Textile schedules. It inserts the Second Schedule; target columns identify FY 2025–26 and FY 2026–27. It does not make every company in those sectors obligated. | [Official eGazette PDF](https://egazette.gov.in/WriteReadData/2026/269375.pdf) |
| G.S.R. 794(E), notification dated 7 September 2026; Gazette issue dated 9 September 2026, No. 726; eGazette publication 21 September 2026 | Final amendment titled Greenhouse Gases Emission Intensity Target (Amendment) Rules, 2026. Direct official PDF retrieved and inspected on 19 November 2026. It substitutes the Petroleum Refinery and Textile entries in the Second Schedule and commences on publication. The schedules were verified as amended; numeric FY 2026–27 rows for BPCL Bina refinery and L.S. Mills textile were extracted into the partial registry. No FY 2025–26 target was loaded for those rows because the amended schedule shows a dash. | [Official eGazette PDF](https://egazette.gov.in/WriteReadData/2026/276352.pdf); archived as `data/regulatory_sources/ccts/GSR_794_E_2026-09-07.pdf`; Gazette ID CG-DL-E-21092026-276352 |
| G.S.R. 517(E), draft dated 26 June 2026 (Gazette ID CG-DL-E-02072026-274012) | **Draft only** for Iron and Steel. The notice explicitly proposes rules and invites objections; the proposed schedule contains 2023–24 baseline/entity rows and FY 2025–26/FY 2026–27 target columns, but those values must not be treated as notified targets. | [BEE-hosted draft Gazette PDF](https://www.beeindia.gov.in/WriteReadData/RTF1984/RTF-PDF-bbce4f833a613eae_1783081829.pdf); [MoEFCC notice archive](https://moef.gov.in/index.php/orders/update?archive=1) |

The 2025 Rules contain certificate formulas, but those formulas are not permission to estimate certificates from arbitrary operational data. The rules tie certificates to an obligated entity, its applicable target and achieved GEI for the compliance year, and equivalent product produced; the detailed procedure, data submission, verification, and entity registration remain material prerequisites. The Phase 2 notebook's `0.70` factor and general scenario inputs are not enough for a legal outcome.

## CCTS sector-by-sector availability

“Target available” below means a final Gazette schedule exists for specified named obligated entities. It does not mean a generic target is available for any facility in that industry. Exact targets vary by obligated entity and product row; the schedules, rather than a sector-level mean, are the authoritative values.

| Sector / schedule label | Official target status on 18 Nov 2026 | Final/draft and obligated entities | Baseline, compliance years, target GEI and product unit | Amendment/currentness notes |
| --- | --- | --- | --- | --- |
| Cement | **Notified** | Final G.S.R. 739(E); scheduled cement plants with registration IDs, not all cement manufacturers. | Baseline 2023–24; compliance FY 2025–26 and FY 2026–27. Entity GEI targets in tCO2e/t equivalent product; schedule includes baseline equivalent major product output in tonnes. Product equivalence requires the relevant schedule/procedure row. | No later amendment to the Cement schedule located in the reviewed official source list. |
| Aluminium | **Notified** | Final G.S.R. 739(E); named smelter/refinery facilities with registration IDs. | Baseline 2023–24; FY 2025–26 and FY 2026–27; entity-specific tCO2e/t equivalent product. | G.S.R. 25(E) added a separate Secondary Aluminium sub-sector schedule; preserve primary/subsector distinction. |
| Secondary Aluminium | **Notified as an Aluminium sub-sector** | Final G.S.R. 25(E); named secondary-aluminium facilities and registration IDs. | Baseline 2023–24; FY 2025–26 and FY 2026–27; entity-specific tCO2e/t equivalent product. | Do not merge with primary aluminium targets. |
| Chlor-Alkali | **Notified** | Final G.S.R. 739(E); named obligated facilities/registration IDs. | Baseline 2023–24; FY 2025–26 and FY 2026–27; entity-specific tCO2e/t equivalent product. The chemical output/equivalence must follow the applicable row and detailed procedure. | No later amendment located in reviewed official listings. |
| Pulp & Paper | **Notified** | Final G.S.R. 739(E); named obligated facilities/registration IDs. | Baseline 2023–24; FY 2025–26 and FY 2026–27; entity-specific tCO2e/t equivalent product. Product mix/equivalent output requires row-level mapping. | No later amendment located in reviewed official listings. |
| Textile | **Notified; schedule subsequently amended** | Final G.S.R. 25(E), then verified final G.S.R. 794(E) substitutes the Textile schedule. Specific listed facilities, including schedule sub-sector distinctions, are obligated. | Baseline 2023–24; entity-specific GEI and equivalent product/output. | Use the G.S.R. 794(E) schedule from 21 September 2026. Sample numeric FY 2026–27 rows are loaded; the registry remains partial. |
| Petroleum Refinery | **Notified; schedule subsequently amended** | Final G.S.R. 25(E), then verified final G.S.R. 794(E) substitutes the refinery schedule. Obligations attach to listed entities/sites and registration numbers. | Baseline 2023–24; target GEI is per schedule-defined equivalent product, with output/normalization details specific to refinery rows. | Use G.S.R. 794(E) from 21 September 2026. The selected BPCL Bina row is loaded for FY 2026–27; the registry remains partial. |
| Petrochemicals | **Notified** | Final G.S.R. 25(E); named obligated entities/sites and registration numbers. | Baseline 2023–24; FY 2025–26 and FY 2026–27 entity targets, tCO2e/t equivalent product. Exact equivalent products are schedule-specific. | No later amendment located in reviewed official listings. |
| Iron & Steel | **No final target verified; draft schedule only** | BEE hosts G.S.R. 517(E), which is a draft notice. Its proposed named-entity table and registration numbers are not final obligations. | Draft proposed a 2023–24 baseline and FY 2025–26/FY 2026–27 targets in tCO2e/t equivalent product. Do not load draft figures as targets. | Recheck eGazette/MoEFCC for any final post-comment notification before implementation. BEE's file title alone says “Amendment Rules”; the PDF's opening text says “draft notification.” |

### Entity, product, and formula requirements for Phase 3

- Store each target against a stable facility/obligated-entity registration number, schedule source, schedule version/effective date, compliance year, and product/sub-sector. A sector dropdown alone cannot establish obligation.
- Capture the exact product definition and output normalization in the Gazette/detailed procedure. All schedules express GEI in tCO2e per tonne of equivalent product, but the product is not interchangeable across sectors or entities. The displayed unit does not make unlike products comparable.
- Use the currently effective schedule. In particular, do not silently combine G.S.R. 25(E) rows for petroleum/textile with their G.S.R. 794(E) replacements.
- Separate an indicative performance gap from legal certificate eligibility. The rules' certificate calculation applies only within the notified compliance system after valid achieved GEI, equivalent output, required reporting and verification for the obligated entity are established.
- Store the official Gazette PDF and a source checksum in the benchmark data pipeline; retain earlier versions for auditability rather than overwriting them.

## BEE PAT source audit

PAT is a designated-consumer energy-efficiency mechanism. BEE describes SEC as net energy input within the designated consumer's gate-to-gate boundary divided by output leaving that boundary. Each cycle sets a baseline and target SEC for designated consumers; product definitions, normalization, and energy types are sector/cycle specific. SEC must remain in its own metric and unit namespace, never be labelled GEI.

Official starting points:

- [BEE PAT overview and cycle outcomes](https://beeindia.gov.in/show_content.php?level=1&lid=72&ls_id=185): describes SEC, gate-to-gate calculation, designated consumers, cycle history, and aggregate measured/verified cycle outcomes.
- [BEE PAT notifications](https://beeindia.gov.in/show_content.php?lang=1&level=2&lid=540&ls_id=605): links PAT Cycle I–VI notices and PAT rules. BEE lists PAT Cycle VII (FY 2022–23 to FY 2024–25) in its PAT overview; reconcile latest cycle target documents with this notification index before extracting values.
- [BEE normalization documents and M&V guidelines](https://beeindia.gov.in/show_content.php?level=3&lid=604&ls_id=684): separate guidance for Aluminium, Cement, Chlor-Alkali, Iron & Steel, Pulp & Paper, and Textile.
- [BEE PAT studies](https://beeindia.gov.in/show_content.php?lang=1&level=3&lid=602&ls_id=686) and the [official cement normalization document](https://www.beeindia.gov.in/sites/default/files/Cement.pdf): historical baseline/target SEC methods, sub-sector/product classifications, and designated-consumer normalization.
- [BEE Impact Assessment 2021–22](https://www.beeindia.gov.in/sites/default/files/publications/files/Impact%20Assessment%202021-22_%20FINAL%20Report_June%202023.pdf): official reported outcomes and sector totals for completed cycles. Aggregate saved energy/emissions do not constitute a sector average SEC or plant-level best-in-class benchmark.

### PAT metric/data availability by requested sector

| Sector | PAT document / cycle availability | SEC and benchmark interpretation | Best-in-class/verified-data status |
| --- | --- | --- | --- |
| Cement | PAT I and later cycle notifications; cement normalization/M&V guidance. | DC-specific baseline/target SEC; product groups include distinct cement and process categories. SEC units vary by boundary/product (for example, thermal SEC in kcal/kg clinker or electrical SEC per tonne cement); normalization is required. | Official completed-cycle aggregate outcome data is available. No reusable current sector-average/best-in-class value verified in the reviewed sources. Historical plant benchmark tables require context and source-row extraction. |
| Aluminium | PAT I and later cycle notifications; aluminum normalization/M&V guidance. | DC/subsector-specific SEC; do not map all aluminum output to one denominator. | Aggregate completed-cycle outcomes available; no current sector-wide average or best-in-class series verified. |
| Secondary Aluminium | Aluminum PAT records exist, but a distinct PAT secondary-aluminum crosswalk was not found in the reviewed index. | Requires confirmation that the specific DC/process is within an aluminum cycle classification and target boundary; do not assume CCTS secondary-aluminum equals a PAT SEC category. | Requires further verification. |
| Chlor-Alkali | PAT I and cycle notifications; Chlor-Alkali normalization/M&V guidance. | DC-specific SEC with sector process/product normalization. | Aggregate cycle outcome exists; no verified sector average/best-in-class value identified. |
| Pulp & Paper | PAT I and cycle notifications; Pulp & Paper normalization/M&V guidance. | Paper/pulp products and process outputs need sub-sector/product-specific SEC units. | Aggregate cycle outcomes exist; no verified current sector average/best-in-class series identified. |
| Textile | PAT I and later cycle notifications; Textile normalization/M&V guidance. | Plant-specific SEC and process/output normalization; textile product mix is material. | Aggregate cycle outcomes exist; no verified sector average/best-in-class series identified. |
| Petroleum Refinery | Added under PAT Cycle II; later PAT cycle notifications, including Cycle VI. | Refinery/DC-specific target SEC and refinery boundary/normalization. | Aggregate cycle status/outcomes published; no comparable current sector average/best-in-class SEC value identified. |
| Petrochemicals | Added under PAT Cycle IV; notification appears in BEE PAT index. | Sector/DC-specific SEC; product mix and plant boundaries must be retained. | A sector notification exists; no verified sector average/best-in-class performance series identified in reviewed material. |
| Iron & Steel | PAT I and later cycle notifications; Iron & Steel normalization/M&V guidance. | DC/process-specific SEC; route, product mix, and boundary must be aligned. | Aggregate cycle outcome exists; no verified current sector average/best-in-class series identified. |

**Data quality distinction:** PAT notifications can establish each DC's baseline and target SEC. BEE's M&V process and cycle outcome reports document verified/completed results at specified aggregation levels. A cycle-wide energy-saving total is not a sector-average SEC. A sector normalization study, target-setting example, average, and best-performing verified DC are different data objects and must not be substituted for one another.

## CCTS/PAT availability matrix

| Sector | CCTS target available | PAT benchmark available | Source status |
| --- | --- | --- | --- |
| Cement | Yes, for named obligated entities | Historical cycle/DC SEC targets and outcome information | CCTS officially notified; PAT officially published historical data; generic mean/best class unavailable |
| Aluminium | Yes, for named facilities/sub-sectors | Historical cycle/DC SEC targets and outcomes | CCTS officially notified; PAT officially published historical data; no sector mean verified |
| Secondary Aluminium | Yes, as a named CCTS Aluminium sub-sector | No distinct PAT crosswalk verified; Aluminium PAT records may be relevant after mapping | CCTS officially notified; PAT requires further verification |
| Chlor-Alkali | Yes, for named obligated entities | Historical cycle/DC SEC targets and outcomes | CCTS officially notified; PAT officially published historical data; no sector mean verified |
| Pulp & Paper | Yes, for named obligated entities | Historical cycle/DC SEC targets and outcomes | CCTS officially notified; PAT officially published historical data; no sector mean verified |
| Textile | Yes, named entities; later schedule replacement | Historical cycle/DC SEC targets and outcomes | CCTS officially notified and amended; PAT official historical data; use current Gazette schedule |
| Petroleum Refinery | Yes, named sites; later schedule replacement | PAT cycle/DC SEC target documents | CCTS officially notified and amended; PAT official documents; current schedule verification required |
| Petrochemicals | Yes, named obligated entities | PAT Cycle IV notification and later cycle material | CCTS officially notified; PAT official cycle documents; no sector mean verified |
| Iron & Steel | No final target verified; draft only | Historical cycle/DC SEC targets and outcomes | CCTS draft notification; PAT official historical data |

## Phase 3 implementation recommendation

Use three separate data layers:

1. **CCTS entity target registry:** one versioned record per Gazette row, including notification, publication/effective date, obligated-entity registration number, facility name/state, sector/subsector, baseline year and GEI, equivalent product definition/output unit, compliance year, target GEI/unit, amendments, and verification status. Only final/current Gazette rows may be `officially_notified`; draft rows belong in a separate non-computable research table.
2. **PAT benchmark registry:** one record per PAT designated consumer and cycle for baseline SEC, target SEC, verified achieved SEC (if publicly available), normalization, energy/output units, cycle years, and source. Keep PAT `SEC` objects separate from GEI objects. Do not synthesize averages from unlike units or products.
3. **Facility calculation input contract:** require a verified mapping to an obligated entity/product boundary before comparing with CCTS. If there is no matching registration or current notified target, return “target unavailable” and do not infer obligation from the sector name.

Certificate calculations should be a separate, gated compliance component. It must require validated reported/verified compliance-year GEI and equivalent output, use the currently effective Gazette schedule and detailed procedure, and present estimated scenario gaps separately from official issuance/trading results.

## Remaining source and data work

- Recheck eGazette and MoEFCC for any final Iron & Steel notification after draft G.S.R. 517(E); do not use proposed figures until final publication is located.
- Parse remaining target rows into a checked dataset from the archived Gazette PDFs, including remaining entities in the current G.S.R. 794(E) refinery/textile schedules. Validate registration IDs, entity names, product output normalization and row counts against the notification tables.
- Resolve the exact PAT Cycle VII target notices and cycle completion/verification status for the sectors before claiming current actual SEC performance.
- Determine which PAT outcome reports publish actual numeric DC-level performance with sufficient permissions and contextual fields to support a meaningful comparison; until then, label sector averages and best-in-class as unavailable.

## Phase 3A local verification update (19 November 2026)

The following official PDFs are archived under `data/regulatory_sources/ccts/` and listed with SHA-256, URLs, page locators and status in `source_register.json`:

- Final G.S.R. 739(E), including the Cement schedule and the verified PPC rows used for the initial partial extract.
- Final G.S.R. 25(E), retained as the historical version for Secondary Aluminium, Petroleum Refinery, Petrochemicals and Textile.
- Final G.S.R. 794(E), retrieved directly from the official eGazette PDF. Its text identifies the 7 September 2026 notification date, the 9 September Gazette issue, and substitution of the Refinery and Textile entries. Gazette ID `CG-DL-E-21092026-276352` identifies eGazette publication on 21 September 2026, which is the commencement date under the amendment's commencement rule.
- BEE's current Detailed Procedure for Compliance Mechanism, listed by BEE on 22 May 2026.
- Draft G.S.R. 517(E), archived to preserve status evidence but kept out of the target registry.

The target registry now contains sixteen entity/year rows: the two Cement PPC entities with both schedule years, plus checked sample rows from Aluminium, Secondary Aluminium, Chlor-Alkali, Pulp and Paper, Petrochemicals, and current 2026–27 Petroleum Refinery and Textile schedules. It is intentionally partial; registry absence means unavailable, not that an entity is exempt. G.S.R. 794(E) refinery/textile rows with a dash for FY 2025–26 are not loaded for that year. No final Iron & Steel target schedule was verified by this update date.


