from __future__ import annotations

import pandas as pd
import streamlit as st

from components.state import initialize, make_scenario_payload
from components.ui import page_header
from modules.database import compare_scenarios, get_scenario_history, save_scenario

initialize(st)
page_header(st, "Scenario history", "Save current session results, review saved scenarios, and compare compatible operational and regulatory metrics.", "WORKSPACE · SCENARIOS")
payload = make_scenario_payload(st.session_state)
has_inputs = bool(payload.get("facility_name"))
if has_inputs:
    st.write(f"Ready to save **{payload['scenario_name']}** for **{payload.get('facility_name')}**.")
    if st.button("Save current scenario", type="primary"):
        scenario_id = save_scenario(payload)
        st.success(f"Scenario saved with ID {scenario_id}.")
else:
    st.info("Enter a facility on Facility Inputs before saving a scenario.")

history = get_scenario_history()
st.subheader("Saved scenarios")
if not history:
    st.info("No saved scenarios yet. Saving creates the SQLite database if needed; existing records are preserved.")
else:
    st.dataframe([{
        "ID": row["id"], "Scenario": row.get("scenario_name"), "Created": row.get("created_at"),
        "Facility": row.get("metadata", {}).get("facility_name"), "Sector": row.get("metadata", {}).get("sector"),
        "Scope 1 (kg CO₂e)": row.get("scope_1_kg_co2e"), "Scope 2 (kg CO₂e)": row.get("scope_2_kg_co2e"),
        "Total (kg CO₂e)": row.get("total_emissions_kg_co2e"),
        "Renewable (kWh)": row.get("metadata", {}).get("renewable_generation_kwh"),
        "Solar prediction (kW)": row.get("predicted_solar_kw"),
        "CCTS GEI": row.get("facility_gei"), "PAT SEC": row.get("pat_sec"),
    } for row in history], use_container_width=True, hide_index=True)
    st.subheader("Compare two scenarios")
    labels = {row["id"]: f"{row.get('scenario_name') or 'Scenario'} · {row.get('metadata', {}).get('facility_name') or 'Facility'} · ID {row['id']}" for row in history}
    ids = list(labels)
    a, b = st.columns(2)
    first_id = a.selectbox("Baseline scenario", ids, format_func=lambda value: labels[value], key="compare_first")
    second_id = b.selectbox("Improved / comparison scenario", ids, index=min(1, len(ids)-1), format_func=lambda value: labels[value], key="compare_second")
    if first_id == second_id:
        st.warning("Select two different scenarios to compare.")
    else:
        comparison = compare_scenarios(first_id, second_id)
        first, second, delta = comparison["first"], comparison["second"], comparison["second_minus_first"]
        comparison_fields = [
            ("Scope 1 emissions", "scope_1_kg_co2e", "kg CO₂e"),
            ("Scope 2 emissions", "scope_2_kg_co2e", "kg CO₂e"),
            ("Total emissions", "total_emissions_kg_co2e", "kg CO₂e"),
            ("Fuel consumption", "fuel_consumption", first.get("metadata", {}).get("fuel_unit") or second.get("metadata", {}).get("fuel_unit") or "unit"),
            ("Electricity consumption", "electricity_kwh", "kWh"),
            ("Renewable generation", "renewable_generation_kwh", "kWh"),
            ("Solar one-step prediction", "predicted_solar_kw", "kW"),
            ("CCTS facility GEI", "facility_gei", first.get("metadata", {}).get("ccts_gei_unit") or second.get("metadata", {}).get("ccts_gei_unit") or "unit"),
            ("CCTS indicative gap", "ccts_estimated_performance_gap_tco2e", "tCO₂e indicative"),
            ("PAT SEC", "pat_sec", first.get("metadata", {}).get("pat_sec_unit") or second.get("metadata", {}).get("pat_sec_unit") or "energy/output"),
        ]
        rows = []
        for label, field, unit in comparison_fields:
            rows.append({"Metric": label, "Baseline": first.get(field), "Comparison": second.get(field),
                         "Change (comparison − baseline)": delta.get(field), "Unit": unit})
        st.dataframe(rows, use_container_width=True, hide_index=True)
        chart_rows = [{"Metric": label, "Baseline": first.get(field), "Comparison": second.get(field)}
                      for label, field, _ in comparison_fields[:7]
                      if first.get(field) is not None or second.get(field) is not None]
        if chart_rows:
            chart = pd.DataFrame(chart_rows).set_index("Metric")
            st.bar_chart(chart)
        st.caption("Deltas are suppressed by the database module when units differ. PAT SEC is separate from CCTS GEI. CCTS gaps are indicative only.")
