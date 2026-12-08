from __future__ import annotations

import streamlit as st

from components.state import initialize
from components.ui import page_header
from modules.pat_benchmarking import calculate_pat_benchmark

initialize(st)
page_header(st, "BEE PAT benchmarking", "Specific Energy Consumption (SEC) is an energy-per-output metric and is kept separate from CCTS GEI.", "REGULATORY · PAT SEC")
facility = st.session_state["facility"]
st.info("A PAT comparison requires an exact designated-consumer, subsector, cycle, target-year, and unit match. Current benchmark data is historical and anonymized; no sector average or live-facility target is inferred.")
with st.form("pat_benchmark"):
    a, b, c = st.columns(3)
    with a:
        sector = st.text_input("PAT sector", value=facility.get("sector", ""))
        subsector = st.text_input("PAT subsector / product group", value=facility.get("subsector", ""))
        designated_consumer = st.text_input("Official designated-consumer name (optional)")
    with b:
        cycles = ["I", "II", "III", "IV", "V", "VI", "VII"]
        cycle = st.selectbox("PAT cycle", cycles)
        target_year = st.text_input("Reporting / target year", value=facility.get("reporting_year", "2024-25"))
        energy_unit = st.selectbox("Energy unit", ["kcal", "Mkcal", "toe", "kWh", "GJ"])
    with c:
        energy = st.number_input("Annual energy consumption", min_value=0.0, value=None, placeholder="Enter energy")
        production_unit = st.selectbox("Production unit", ["kg", "tonne", "unit"])
        production_default = facility.get("production_quantity")
        production = st.number_input("Annual production", min_value=0.0, value=production_default, placeholder="Enter production")
    normalized = st.checkbox("Energy and output are normalized to the selected PAT cycle methodology")
    submitted = st.form_submit_button("Calculate facility SEC and check benchmark", type="primary")
if submitted:
    st.session_state["pat_result"] = None
    if energy is None or production is None or production <= 0:
        st.error("Energy must be supplied and production must be greater than zero.")
    else:
        try:
            result = calculate_pat_benchmark(sector=sector, subsector=subsector,
                designated_consumer=designated_consumer or None, energy_consumption=energy,
                annual_production=production, reporting_year=target_year, energy_unit=energy_unit,
                production_unit=production_unit, pat_cycle=cycle, pat_normalized=normalized)
            st.session_state["pat_result"] = result
        except (ValueError, TypeError) as exc:
            st.error(f"Unable to calculate PAT SEC: {exc}")

result = st.session_state.get("pat_result")
if result:
    st.subheader("Facility SEC")
    st.metric("Specific Energy Consumption", f"{result['facility_sec']:.6g} {result['sec_unit']}")
    status = result["benchmark_status"]
    st.markdown(f"**Benchmark status:** `{status}`")
    values = {"Facility SEC": result.get("facility_sec"), "PAT baseline SEC": result.get("baseline_sec"),
              "PAT target SEC": result.get("target_sec"), "Actual verified SEC": result.get("actual_sec"),
              "Difference from target": result.get("difference_from_target"),
              "Estimated energy gap": result.get("estimated_energy_gap_vs_target")}
    st.dataframe([{"Metric": key, "Value": value, "Unit": result.get("sec_unit") if key != "Estimated energy gap" else result.get("estimated_energy_savings_unit")}
                  for key, value in values.items()], hide_index=True, use_container_width=True)
    for note in result.get("notes", []):
        st.caption(note)
    if result.get("source_url"):
        st.markdown(f"Official source: [{result.get('source_publication') or 'BEE PAT source'}]({result['source_url']})")
    if status != "BENCHMARK_AVAILABLE":
        st.info("PAT baseline/target comparison is unavailable for this facility mapping. Facility SEC is still shown separately with the supplied energy/output units.")
    st.caption("PAT SEC is not converted to, combined with, or represented as CCTS GEI.")
