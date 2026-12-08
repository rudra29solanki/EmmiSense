from __future__ import annotations

import json

import streamlit as st

from config import BENCHMARK_DIR
from components.state import initialize
from components.ui import page_header
from modules.emissions import calculate_avoided_emissions, calculate_scope_1, calculate_scope_2, calculate_total_emissions, convert_emissions

initialize(st)
page_header(st, "Emissions analysis", "Scope 1 and Scope 2 calculations use the shared unit-aware emissions module. Factors are explicit and provenance is visible.", "ANALYTICS · EMISSIONS")
facility = st.session_state["facility"]
st.write(f"Facility: **{facility.get('facility_name') or 'Not set'}** · Reporting year: **{facility.get('reporting_year') or 'Not set'}**")
factor_data = json.loads((BENCHMARK_DIR / "emission_factors.json").read_text(encoding="utf-8"))
grid_entry = next((f for f in factor_data["factors"] if f.get("applicable_energy_type") == "purchased_electricity"), {})
st.warning("No verified emission factors are bundled. The registry grid value is explicitly illustrative and must not be treated as official.")
mode = st.radio("Calculation mode", ["Verified factor entered by user", "Illustrative demonstration"], horizontal=True)
if mode == "Illustrative demonstration":
    st.info("Illustrative mode is explicitly selected. Grid factor from the local registry: 0.70 kg CO₂e/kWh. Fuel factors still require a value; no fuel factor is invented.")

with st.form("emissions_analysis"):
    st.subheader("Factor inputs")
    a, b = st.columns(2)
    with a:
        grid_factor = (st.number_input("Grid factor (kg CO₂e/kWh)", min_value=0.0, value=float(grid_entry["value"]), key="illustrative_grid_factor")
                       if mode == "Illustrative demonstration" else
                       st.number_input("Grid factor (kg CO₂e/kWh)", min_value=0.0, value=None, placeholder="Enter cited factor"))
        grid_source = (grid_entry.get("source") or "Illustrative notebook demonstration constant") if mode == "Illustrative demonstration" else st.text_input("Grid factor source / citation")
    with b:
        fuel_unit = facility.get("fuel_unit") or "m3"
        fuel_factor_unit = st.selectbox("Fuel factor mass unit", [f"kg CO₂e/{fuel_unit}", f"t CO₂e/{fuel_unit}"])
        fuel_factor = st.number_input("Fuel factor (optional)", min_value=0.0, value=None, placeholder="Enter cited factor")
        fuel_source = st.text_input("Fuel factor source / citation")
    submitted = st.form_submit_button("Calculate emissions", type="primary")

if submitted:
    result = {"mode": mode, "factor_provenance": {}, "scope_1_kg_co2e": None,
              "scope_2_kg_co2e": None, "total_emissions_kg_co2e": None,
              "avoided_tco2e": None, "unavailable": []}
    grid_factor_usable = grid_factor is not None and (
        mode == "Illustrative demonstration" or bool(grid_source.strip())
    )
    electricity = facility.get("electricity_kwh")
    if electricity is None:
        result["unavailable"].append("Scope 2 unavailable — electricity consumption is required.")
    elif grid_factor is None or (mode != "Illustrative demonstration" and not grid_source.strip()):
        result["unavailable"].append("Calculation unavailable — verified emission factor required.")
    else:
        try:
            scope2 = calculate_scope_2(electricity, grid_factor, "kg CO₂e/kWh")
            result["scope_2_kg_co2e"] = scope2["emissions"]
            result["scope_2_assumptions"] = scope2["assumptions"]
            result["factor_provenance"]["grid"] = {"factor": grid_factor, "unit": "kg CO₂e/kWh", "source": grid_source,
                "status": "illustrative_unverified" if mode == "Illustrative demonstration" else "user_supplied_not_independently_verified"}
        except ValueError as exc:
            result["unavailable"].append(f"Scope 2 unavailable: {exc}")
    fuel_qty = facility.get("fuel_consumption")
    if fuel_qty is None:
        result["unavailable"].append("Scope 1 unavailable — fuel consumption is required.")
    elif fuel_factor is None or not fuel_source.strip():
        result["unavailable"].append("Calculation unavailable — verified emission factor required for Scope 1.")
    else:
        try:
            scope1 = calculate_scope_1(facility.get("fuel_type") or "Unspecified fuel", fuel_qty,
                                       fuel_unit, fuel_factor, fuel_factor_unit)
            result["scope_1_kg_co2e"] = scope1["emissions"]
            result["scope_1_assumptions"] = scope1["assumptions"]
            result["factor_provenance"]["fuel"] = {"factor": fuel_factor, "unit": fuel_factor_unit,
                "source": fuel_source or None, "status": "user_supplied_not_independently_verified"}
        except ValueError as exc:
            result["unavailable"].append(f"Scope 1 unavailable: {exc}")
    if result["scope_1_kg_co2e"] is not None and result["scope_2_kg_co2e"] is not None:
        totals = calculate_total_emissions(result["scope_1_kg_co2e"], result["scope_2_kg_co2e"])
        result["total_emissions_kg_co2e"] = totals["total"]
        production = facility.get("production_quantity")
        if production is not None and production > 0:
            result["emission_intensity_kg_co2e_per_unit"] = totals["total"] / production
            result["emission_intensity_unit"] = f"kg CO₂e/{facility.get('production_unit')}"
    renewable = facility.get("renewable_generation_kwh")
    if renewable is not None and renewable > 0:
        if not grid_factor_usable:
            result["unavailable"].append("Avoided emissions unavailable — verified grid factor required.")
        else:
            avoided = calculate_avoided_emissions(renewable, grid_factor, "kg CO₂e/kWh")
            result["avoided_tco2e"] = avoided["tco2e"]
            result["avoided_emissions_status"] = "illustrative estimate" if mode == "Illustrative demonstration" else "estimate using user supplied factor"
    st.session_state["emissions_result"] = result

result = st.session_state.get("emissions_result")
if result:
    st.subheader("Results")
    a, b, c = st.columns(3)
    a.metric("Scope 1", f"{result['scope_1_kg_co2e']:,.2f} kg CO₂e" if result.get("scope_1_kg_co2e") is not None else "Unavailable")
    b.metric("Scope 2", f"{result['scope_2_kg_co2e']:,.2f} kg CO₂e" if result.get("scope_2_kg_co2e") is not None else "Unavailable")
    c.metric("Total emissions", f"{result['total_emissions_kg_co2e']:,.2f} kg CO₂e" if result.get("total_emissions_kg_co2e") is not None else "Unavailable")
    if result.get("total_emissions_kg_co2e") is None and any("Calculation unavailable" in item for item in result["unavailable"]):
        st.warning("Calculation unavailable — verified emission factor required.")
    if result.get("emission_intensity_kg_co2e_per_unit") is not None:
        st.metric("Emission intensity", f"{result['emission_intensity_kg_co2e_per_unit']:,.4f} {result['emission_intensity_unit']}")
    if result.get("avoided_tco2e") is not None:
        st.metric("Avoided emissions", f"{result['avoided_tco2e']:,.4f} tCO₂e", help="Estimate only; not a credit issuance quantity.")
        st.caption(result.get("avoided_emissions_status", "Estimate"))
    for issue in result["unavailable"]:
        st.info(issue)
    st.markdown("**Factor provenance**")
    st.json(result["factor_provenance"])
    if result["mode"] == "Illustrative demonstration":
        st.error("ILLUSTRATIVE RESULTS — not verified and not suitable for regulatory reporting.")
    else:
        st.caption("User-supplied source references are not independently verified by EmmiSense.")
    assumptions = result.get("scope_1_assumptions", []) + result.get("scope_2_assumptions", [])
    if assumptions:
        with st.expander("Calculation assumptions"):
            for item in assumptions:
                st.write(f"• {item}")
else:
    st.info("Enter operational consumption on Facility Inputs. Calculations remain unavailable until required data and factors are supplied.")
