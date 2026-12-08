from __future__ import annotations

import streamlit as st

from components.state import initialize
from components.ui import page_header

initialize(st)
page_header(st, "Facility inputs", "Enter facility identity and operating data. Values remain in this session until saved as a scenario.", "WORKSPACE · INPUTS")
current = st.session_state["facility"]
sectors = ["Cement", "Aluminium", "Secondary Aluminium", "Chlor-Alkali", "Pulp and Paper", "Textile", "Petroleum Refinery", "Petrochemicals", "Iron and Steel", "Other"]
production_units = ["tonne", "kg", "unit", "MBBLS", "NRGF"]
fuel_units = ["L", "kg", "tonne", "m3", "kWh"]
with st.form("facility_inputs"):
    st.subheader("Facility identity and production")
    a, b, c = st.columns(3)
    with a:
        facility_name = st.text_input("Facility name", value=current.get("facility_name") or "")
        sector = st.selectbox("Manufacturing sector", sectors, index=sectors.index(current.get("sector", "Cement")) if current.get("sector") in sectors else 0)
        subsector = st.text_input("Subsector", value=current.get("subsector") or "")
    with b:
        product = st.text_input("Product", value=current.get("product") or "")
        registration = st.text_input("CCTS entity registration identifier", value=current.get("registration_identifier") or "")
        production_unit = st.selectbox("Production unit", production_units, index=production_units.index(current.get("production_unit", "tonne")) if current.get("production_unit", "tonne") in production_units else 0)
    with c:
        production = st.number_input("Annual production (leave empty if unavailable)", min_value=0.0, value=current.get("production_quantity"), placeholder="Enter quantity", step=1.0, format="%.3f")
        reporting_year = st.text_input("Reporting year", value=current.get("reporting_year") or "2025-26")
        compliance_year = st.selectbox("CCTS compliance year", ["2025-26", "2026-27"], index=0 if current.get("compliance_year") == "2025-26" else 1)
    st.subheader("Operational information")
    d, e, f = st.columns(3)
    with d:
        fuel_types = ["Natural gas", "Diesel", "Petrol", "Coal", "Other"]
        fuel_type = st.selectbox("Fuel type", fuel_types, index=fuel_types.index(current.get("fuel_type", "Natural gas")))
        fuel_unit = st.selectbox("Fuel unit", fuel_units, index=fuel_units.index(current.get("fuel_unit", "m3")))
        fuel_consumption = st.number_input("Annual fuel consumption (optional)", min_value=0.0, value=current.get("fuel_consumption"), placeholder="Enter quantity", step=1.0)
    with e:
        electricity = st.number_input("Annual electricity consumption (kWh, optional)", min_value=0.0, value=current.get("electricity_kwh"), placeholder="Enter kWh", step=100.0)
    with f:
        solar_capacity = st.number_input("Installed solar capacity (kW, optional)", min_value=0.0, value=current.get("solar_capacity_kw"), placeholder="Enter kW", step=1.0)
        renewable = st.number_input("Annual renewable generation (kWh, optional)", min_value=0.0, value=current.get("renewable_generation_kwh"), placeholder="Enter kWh", step=100.0)
    scenario_name = st.text_input("Scenario label", value=st.session_state.get("scenario_name", "Facility scenario"))
    submitted = st.form_submit_button("Save inputs to this session", type="primary")
if submitted:
    if not facility_name.strip():
        st.error("Enter a facility name before saving inputs.")
    elif production is not None and production <= 0:
        st.error("Production must be greater than zero when supplied for intensity calculations.")
    else:
        st.session_state["facility"] = {
            "facility_name": facility_name.strip(), "sector": sector, "subsector": subsector.strip(),
            "product": product.strip(), "registration_identifier": registration.strip(),
            "production_quantity": production, "production_unit": production_unit,
            "reporting_year": reporting_year.strip(), "compliance_year": compliance_year,
            "fuel_type": fuel_type, "fuel_consumption": fuel_consumption, "fuel_unit": fuel_unit,
            "electricity_kwh": electricity, "solar_capacity_kw": solar_capacity,
            "renewable_generation_kwh": renewable,
        }
        st.session_state["scenario_name"] = scenario_name.strip() or facility_name.strip()
        for key in ("emissions_result", "ccts_mapping", "ccts_result", "pat_result"):
            st.session_state[key] = None
        st.success("Facility inputs saved to this session. Continue to the analysis pages to calculate results.")
if current.get("facility_name"):
    st.caption(f"Current session facility: {current['facility_name']} · {current.get('sector')}")
