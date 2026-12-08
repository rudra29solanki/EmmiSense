from __future__ import annotations

import json
import streamlit as st

from config import BENCHMARK_DIR
from components.state import initialize
from components.ui import page_header
from modules.ccts_compliance import calculate_ccts_gei
from modules.regulatory_mapping import map_regulatory_target

initialize(st)
page_header(st, "CCTS compliance analysis", "Exact entity, product, unit, and year mapping is required. A sector label alone never establishes obligation.", "REGULATORY · CCTS GEI")
facility = st.session_state["facility"]
registry = json.loads((BENCHMARK_DIR / "ccts_targets.json").read_text(encoding="utf-8"))["records"]
sectors = sorted({row["sector"] for row in registry} | {"Secondary Aluminium", "Iron and Steel", "Other"})
default_sector = facility.get("sector") if facility.get("sector") in sectors else sectors[0]
with st.form("ccts_mapping_calculation"):
    st.subheader("Entity and target mapping")
    sector = st.selectbox("Sector", sectors, index=sectors.index(default_sector))
    sector_records = [r for r in registry if r["sector"] == sector or
                      (sector == "Secondary Aluminium" and r.get("subsector") == "Secondary Aluminium")]
    entities = ["Enter facility manually"] + [f"{r['entity_name']} · {r['entity_registration_identifier']} · {r['product']} · FY {r['compliance_year']}" for r in sector_records]
    entity_choice = st.selectbox("Schedule entity (optional)", entities)
    selected = sector_records[entities.index(entity_choice) - 1] if entity_choice != entities[0] else None
    a, b = st.columns(2)
    with a:
        entity_name = st.text_input("Official entity / plant name", value=selected["entity_name"] if selected else facility.get("facility_name", ""))
        registration = st.text_input("Entity registration identifier", value=selected["entity_registration_identifier"] if selected else facility.get("registration_identifier", ""))
        product_options = sorted({r["product"] for r in sector_records})
        if product_options:
            product_choices = ["Enter product manually"] + product_options
            product_index = product_choices.index(selected["product"]) if selected and selected["product"] in product_choices else 0
            product_choice = st.selectbox("Scheduled equivalent product", product_choices, index=product_index)
            product = st.text_input("Product declaration", value="" if product_choice == "Enter product manually" else product_choice) if product_choice == "Enter product manually" else product_choice
        else:
            product = st.text_input("Product")
    with b:
        product_unit = st.text_input("Scheduled production unit", value=selected["applicable_production_unit"] if selected else facility.get("production_unit", "tonne"))
        year_options = sorted({r["compliance_year"] for r in sector_records} | {"2024-25", "2025-26", "2026-27", "2027-28"})
        year = st.selectbox("Compliance year", year_options, index=year_options.index(selected["compliance_year"]) if selected and selected["compliance_year"] in year_options else 0)
    st.subheader("CCTS boundary inputs · tCO₂e")
    c1, c2, c3 = st.columns(3)
    with c1:
        direct = st.number_input("Direct energy emissions", min_value=0.0, value=None, placeholder="Verified boundary value")
    with c2:
        indirect = st.number_input("Indirect imported-energy emissions", min_value=0.0, value=None, placeholder="Verified boundary value")
    with c3:
        process = st.number_input("Process emissions (reported separately)", min_value=0.0, value=0.0)
    output_default = facility.get("production_quantity")
    output = st.number_input("Equivalent product output", min_value=0.0, value=output_default, placeholder="Enter normalized output")
    method_ref = st.text_input("Detailed procedure / methodology reference", value="BEE Detailed Procedure for Compliance Mechanism under CCTS (22 May 2026)")
    verified = st.checkbox("The entered direct/indirect emissions and equivalent output are verified and CCTS-boundary aligned")
    submitted = st.form_submit_button("Map entity and calculate supported comparison", type="primary")

if submitted:
    mapping = map_regulatory_target(sector=sector, entity_name=entity_name, registration_number=registration or None,
                                    product=product, production_unit=product_unit, compliance_year=year)
    st.session_state["ccts_mapping"] = mapping
    result = None
    error = None
    if mapping["status"] == "VERIFIED_MATCH":
        if not verified:
            error = "Mapped target found, but the comparison is withheld until CCTS-boundary inputs are confirmed as verified."
        elif direct is None or indirect is None:
            error = "Direct and indirect CCTS-boundary values are both required."
        elif output is None or output <= 0:
            error = "Equivalent output must be greater than zero for intensity calculations."
        else:
            try:
                result = calculate_ccts_gei(mapping_result=mapping,
                    emissions_components={"direct_energy_tco2e": direct, "indirect_energy_tco2e": indirect, "process_tco2e": process},
                    emissions_verification_status="verified", equivalent_product_output=output,
                    product_unit=product_unit, compliance_year=year, methodology_reference=method_ref)
            except (ValueError, TypeError) as exc:
                error = str(exc)
    st.session_state["ccts_result"] = result
    st.session_state["ccts_error"] = error

mapping = st.session_state.get("ccts_mapping")
result = st.session_state.get("ccts_result")
if mapping:
    st.subheader("Mapping status")
    if mapping["status"] == "VERIFIED_MATCH":
        st.success(mapping["explanation"])
    else:
        st.warning(f"{mapping['status']}: {mapping['explanation']}")
    if mapping.get("matching_entity"):
        target = mapping["matching_entity"]
        t1, t2, t3 = st.columns(3)
        t1.metric("Target GEI", f"{target['target_gei']} {target['gei_unit']}" if mapping["status"] == "VERIFIED_MATCH" else "Unavailable")
        t2.metric("Compliance year", target.get("compliance_year", "—"))
        t3.metric("Entity registration", target.get("entity_registration_identifier", "—"))
        if mapping.get("source_url"):
            st.markdown(f"Official source: [{mapping.get('applicable_notification')}]({mapping['source_url']})")
    error = st.session_state.get("ccts_error")
    if error:
        st.info(error)
    if result:
        st.subheader("Indicative performance comparison")
        a, b, c = st.columns(3)
        a.metric("Facility GEI", f"{result['facility_gei']:.5f} {result['gei_unit']}")
        b.metric("Target GEI", f"{result['applicable_target_gei']:.5f} {result['gei_unit']}")
        c.metric("Estimated gap", f"{result['estimated_performance_gap_tco2e']:.4f} tCO₂e", result["performance_gap_type"].replace("_", " "))
        st.caption(f"Source: {result['source_notification']} · {result['applicable_entity']} · {result['compliance_year']}")
        st.markdown(f"[Open Gazette source]({result['source_url']})")
        st.warning("Indicative GEI gap only. This is not a certificate quantity, issuance, trading result, or legal compliance status.")
    elif mapping["status"] == "VERIFIED_MATCH" and mapping.get("matching_entity", {}).get("sector") != "Cement":
        st.info("The target row maps, but the current CCTS calculation module supports Cement only. No facility GEI or gap is calculated for this sector.")
