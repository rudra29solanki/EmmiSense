"""Session-state and saved scenario helpers."""
from __future__ import annotations

from typing import Any


def initialize(st: Any) -> None:
    st.session_state.setdefault("facility", {
        "facility_name": "", "sector": "Cement", "subsector": "", "product": "",
        "registration_identifier": "", "production_quantity": None, "production_unit": "tonne",
        "reporting_year": "2025-26", "compliance_year": "2025-26", "fuel_type": "Natural gas",
        "fuel_consumption": None, "fuel_unit": "m3", "electricity_kwh": None,
        "solar_capacity_kw": None, "renewable_generation_kwh": None,
    })
    st.session_state.setdefault("scenario_name", "Facility scenario")
    st.session_state.setdefault("emissions_result", None)
    st.session_state.setdefault("ccts_mapping", None)
    st.session_state.setdefault("ccts_result", None)
    st.session_state.setdefault("pat_result", None)
    st.session_state.setdefault("solar_result", None)


def make_scenario_payload(state: Any) -> dict[str, Any]:
    facility = dict(state.get("facility", {}))
    emissions = state.get("emissions_result") or {}
    ccts = state.get("ccts_result") or {}
    pat = state.get("pat_result") or {}
    solar = state.get("solar_result") or {}
    payload: dict[str, Any] = {
        "scenario_name": state.get("scenario_name") or facility.get("facility_name") or "Facility scenario",
        "facility_name": facility.get("facility_name"),
        "sector": facility.get("sector"), "subsector": facility.get("subsector"),
        "product": facility.get("product"), "registration_identifier": facility.get("registration_identifier"),
        "production_quantity": facility.get("production_quantity"),
        "production_unit": facility.get("production_unit"),
        "reporting_year": facility.get("reporting_year"),
        "compliance_year": facility.get("compliance_year"),
        "fuel_type": facility.get("fuel_type"), "fuel_consumption": facility.get("fuel_consumption"),
        "fuel_unit": facility.get("fuel_unit"), "electricity_kwh": facility.get("electricity_kwh"),
        "solar_capacity_kw": facility.get("solar_capacity_kw"),
        "renewable_generation_kwh": facility.get("renewable_generation_kwh"),
        "ccts_mapping_status": (state.get("ccts_mapping") or {}).get("status"),
        "ccts_verification_status": ccts.get("verification_status"),
        "ccts_gei_unit": ccts.get("gei_unit"), "ccts_gap_unit": "tCO2e indicative" if ccts else None,
        "ccts_source_notification": ccts.get("source_notification"), "ccts_source_url": ccts.get("source_url"),
        "pat_benchmark_status": pat.get("benchmark_status"), "pat_cycle": pat.get("pat_cycle"),
        "pat_source_publication": pat.get("source_publication"), "pat_source_url": pat.get("source_url"),
        "pat_verification_status": pat.get("verification_status"), "pat_sec_unit": pat.get("sec_unit"),
        "pat_energy_unit": pat.get("estimated_energy_savings_unit"),
        "solar_one_step_prediction_kw": solar.get("prediction_kw"),
        "predicted_solar_kw": solar.get("prediction_kw"),
        "solar_forecast_timestamp": solar.get("forecast_timestamp"),
        "calculation_provenance": {
            "emissions": emissions, "ccts": ccts, "pat": pat, "solar": solar,
        },
    }
    if emissions.get("scope_1_kg_co2e") is not None:
        payload["scope_1_kg_co2e"] = emissions["scope_1_kg_co2e"]
    if emissions.get("scope_2_kg_co2e") is not None:
        payload["scope_2_kg_co2e"] = emissions["scope_2_kg_co2e"]
    if emissions.get("total_emissions_kg_co2e") is not None:
        payload["total_emissions_kg_co2e"] = emissions["total_emissions_kg_co2e"]
    if emissions.get("avoided_tco2e") is not None:
        payload["avoided_tco2e"] = emissions["avoided_tco2e"]
    for key in ("facility_gei", "applicable_target_gei", "gei_difference_achieved_minus_target", "estimated_performance_gap_tco2e"):
        if key in ccts:
            mapped = {
                "facility_gei": "facility_gei", "applicable_target_gei": "ccts_target_gei",
                "gei_difference_achieved_minus_target": "ccts_gei_difference",
                "estimated_performance_gap_tco2e": "ccts_estimated_performance_gap_tco2e",
            }[key]
            payload[mapped] = ccts[key]
    for source, target in (
        ("facility_sec", "pat_sec"), ("baseline_sec", "pat_baseline_sec"),
        ("target_sec", "pat_target_sec"), ("difference_from_target", "pat_difference_from_target"),
        ("estimated_energy_savings", "pat_estimated_energy_savings"),
        ("estimated_energy_gap_vs_target", "pat_estimated_energy_gap"),
    ):
        if pat.get(source) is not None:
            payload[target] = pat[source]
    return payload
