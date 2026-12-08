"""Streamlit workflow for separate CCTS and PAT decision-support results."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import BENCHMARK_DIR


SECTORS = [
    "Cement", "Aluminium", "Secondary Aluminium", "Chlor-Alkali", "Pulp and Paper",
    "Textile", "Petroleum Refinery", "Petrochemicals", "Iron and Steel",
]


def _show_plot(st: Any, path: Path | None) -> None:
    if path is not None and path.exists():
        st.image(str(path), use_container_width=True)


def run() -> None:
    try:
        import streamlit as st
    except ImportError as exc:
        raise RuntimeError("Install Streamlit with `pip install -r requirements.txt` to run the dashboard.") from exc

    from modules.ccts_compliance import calculate_ccts_gei
    from modules.database import compare_scenarios, get_scenario_history, save_scenario
    from modules.emissions import calculate_total_emissions
    from modules.pat_benchmarking import calculate_pat_benchmark
    from modules.regulatory_mapping import map_regulatory_target
    from modules.regulatory_plots import (
        plot_ccts_gap, plot_ccts_gei, plot_ccts_scenario_history,
        plot_pat_improvement, plot_pat_scenario_history, plot_pat_sec,
    )

    st.set_page_config(page_title="EmmiSense Regulatory Intelligence", layout="wide")
    st.title("EmmiSense | CCTS and PAT decision support")
    st.caption(
        "CCTS GEI and PAT SEC are separate metrics. Results are decision-support estimates, not official filings, "
        "certificate issuance, certificate holdings, trades, or legal compliance determinations."
    )

    with st.form("regulatory_scenario"):
        st.subheader("Facility and CCTS mapping")
        left, right = st.columns(2)
        with left:
            facility_id = st.text_input("Facility identifier (your label)")
            sector = st.selectbox("Sector", SECTORS)
            ccts_rows = json.loads((BENCHMARK_DIR / "ccts_targets.json").read_text(encoding="utf-8"))["records"]
            entity_rows = [
                r for r in ccts_rows
                if r["sector"] == sector
                or (sector == "Secondary Aluminium" and r["sector"] == "Aluminium"
                    and r.get("subsector") == "Secondary Aluminium")
            ]
            entity_choices = ["Enter manually / no verified row"] + [
                f"{r['entity_name']} [{r['entity_registration_identifier']}]" for r in entity_rows
            ]
            selected_entity = st.selectbox("Verified CCTS schedule entity (optional)", entity_choices)
            selected_index = entity_choices.index(selected_entity) - 1
            selected_row = entity_rows[selected_index] if selected_index >= 0 else None
            facility_name = st.text_input(
                "Official entity / plant name", value=selected_row["entity_name"] if selected_row else ""
            )
            registration = st.text_input(
                "CCTS registration number (if published)",
                value=selected_row["entity_registration_identifier"] if selected_row else "",
            )
            product_options = sorted({r["product"] for r in entity_rows})
            if product_options:
                product = st.selectbox("Product", product_options)
            else:
                product = st.text_input("Product")
            compliance_year = st.selectbox("CCTS compliance year", ["2025-26", "2026-27"])
            production = st.number_input("Equivalent product output", min_value=0.0, value=0.0, step=1.0)
            production_unit = st.selectbox("Equivalent product unit", ["tonne", "kg"])
        with right:
            st.markdown("**CCTS boundary components (tCO2e)**")
            direct_energy = st.number_input("Direct energy emissions", min_value=0.0, value=0.0)
            indirect_energy = st.number_input("Indirect imported energy emissions", min_value=0.0, value=0.0)
            process_emissions = st.number_input("Process emissions (reported separately)", min_value=0.0, value=0.0)
            emissions_verified = st.checkbox("Inputs are verified CCTS-boundary values with equivalent output normalization")
            methodology = st.text_input(
                "CCTS methodology reference",
                value="BEE Detailed Procedure for Compliance Mechanism under CCTS (22 May 2026), sections 3.4 and Annexure II",
            )
            st.markdown("**Optional Scope totals for scenario comparison (kg CO2e)**")
            include_scopes = st.checkbox("Enter separately calculated Scope 1 and Scope 2 totals")
            scope1 = scope2 = None
            if include_scopes:
                scope1 = st.number_input("Scope 1 emissions (kg CO2e)", min_value=0.0, value=0.0)
                scope2 = st.number_input("Scope 2 emissions (kg CO2e)", min_value=0.0, value=0.0)

        st.subheader("PAT SEC inputs")
        pat_cols = st.columns(4)
        with pat_cols[0]:
            pat_dc = st.text_input("PAT designated-consumer name")
            pat_cycle = st.selectbox("PAT cycle", ["I", "II", "III", "IV", "V", "VI", "VII"])
        with pat_cols[1]:
            pat_subsector = st.text_input("PAT subsector / product group")
            pat_year = st.text_input("PAT reporting / target year", value="2024-25")
        with pat_cols[2]:
            energy_consumption = st.number_input("Annual PAT energy consumption", min_value=0.0, value=0.0)
            energy_unit = st.selectbox("Energy unit", ["kcal", "Mkcal", "toe", "kWh", "GJ"])
        with pat_cols[3]:
            pat_production = st.number_input("Annual PAT production", min_value=0.0, value=0.0)
            pat_production_unit = st.selectbox("PAT production unit", ["kg", "tonne", "unit"])
            pat_normalized = st.checkbox("Facility SEC is normalized to the selected PAT cycle methodology")

        scenario_name = st.text_input("Scenario name", value="Facility scenario")
        submitted = st.form_submit_button("Validate mapping and calculate")

    if submitted:
        mapping = map_regulatory_target(
            sector=sector, entity_name=facility_name, registration_number=registration or None,
            product=product, production_unit=production_unit, compliance_year=compliance_year,
        )
        st.session_state["emmisense_mapping"] = mapping
        ccts_result = None
        if mapping["status"] == "VERIFIED_MATCH":
            if not emissions_verified:
                st.warning("The entity/product/year maps, but CCTS results are withheld until you confirm verified boundary inputs.")
            elif production_unit not in {"tonne", "tonnes", "t"}:
                st.error("CCTS Cement output must be expressed in tonnes.")
            elif production <= 0:
                st.error("Equivalent product output must be greater than zero.")
            else:
                ccts_result = calculate_ccts_gei(
                    mapping_result=mapping,
                    emissions_components={
                        "direct_energy_tco2e": direct_energy,
                        "indirect_energy_tco2e": indirect_energy,
                        "process_tco2e": process_emissions,
                    },
                    emissions_verification_status="verified",
                    equivalent_product_output=production,
                    product_unit=production_unit,
                    compliance_year=compliance_year,
                    methodology_reference=methodology,
                )
        st.session_state["emmisense_ccts_result"] = ccts_result
        try:
            pat_result = calculate_pat_benchmark(
                sector=sector,
                subsector=pat_subsector,
                designated_consumer=pat_dc or None,
                energy_consumption=energy_consumption,
                annual_production=pat_production,
                reporting_year=pat_year,
                energy_unit=energy_unit,
                production_unit=pat_production_unit,
                pat_cycle=pat_cycle,
                pat_normalized=pat_normalized,
            )
        except (TypeError, ValueError) as exc:
            pat_result = {"benchmark_status": "INVALID_INPUT", "error": str(exc), "metric_namespace": "PAT_SEC"}
        st.session_state["emmisense_pat_result"] = pat_result
        scenario = {"scenario_name": scenario_name}
        if include_scopes and scope1 is not None and scope2 is not None:
            totals = calculate_total_emissions(scope1, scope2)
            scenario.update({
                "scope_1_kg_co2e": totals["scope_1"],
                "scope_2_kg_co2e": totals["scope_2"],
                "total_emissions_kg_co2e": totals["total"],
            })
        scenario.update({
            "facility_gei": ccts_result["facility_gei"] if ccts_result else None,
            "production_quantity": production if production > 0 else None,
            "ccts_target_gei": ccts_result["applicable_target_gei"] if ccts_result else None,
            "ccts_gei_difference": ccts_result["gei_difference_achieved_minus_target"] if ccts_result else None,
            "ccts_estimated_performance_gap_tco2e": ccts_result["estimated_performance_gap_tco2e"] if ccts_result else None,
            "pat_sec": pat_result["facility_sec"],
            "pat_baseline_sec": pat_result["baseline_sec"],
            "pat_target_sec": pat_result["target_sec"],
            "pat_difference_from_target": pat_result["difference_from_target"],
            "pat_estimated_energy_savings": pat_result["estimated_energy_savings"],
            "pat_estimated_energy_gap": pat_result["estimated_energy_gap_vs_target"],
            "facility_id": facility_id or None,
            "facility_name": facility_name or None,
            "sector": sector,
            "product": product,
            "production_unit": production_unit,
            "reporting_year": compliance_year,
            "ccts_mapping_status": mapping["status"],
            "ccts_source_notification": ccts_result["source_notification"] if ccts_result else None,
            "ccts_source_url": ccts_result["source_url"] if ccts_result else None,
            "ccts_verification_status": ccts_result["verification_status"] if ccts_result else "not_calculated",
            "ccts_gei_unit": ccts_result["gei_unit"] if ccts_result else None,
            "ccts_gap_unit": "tCO2e indicative" if ccts_result else None,
            "pat_cycle": pat_cycle,
            "pat_source_publication": pat_result["source_publication"],
            "pat_source_url": pat_result["source_url"],
            "pat_verification_status": pat_result["verification_status"],
            "pat_sec_unit": pat_result["sec_unit"],
            "pat_energy_unit": pat_result["estimated_energy_savings_unit"],
            "ccts_mapping_explanation": mapping["explanation"],
            "pat_benchmark_status": pat_result["benchmark_status"],
            "ccts_calculation": ccts_result,
            "pat_calculation": pat_result,
        })
        st.session_state["emmisense_scenario"] = scenario

    mapping = st.session_state.get("emmisense_mapping")
    ccts_result = st.session_state.get("emmisense_ccts_result")
    pat_result = st.session_state.get("emmisense_pat_result")
    scenario = st.session_state.get("emmisense_scenario")
    if mapping:
        st.subheader("CCTS mapping result")
        if mapping["status"] == "VERIFIED_MATCH":
            st.success(mapping["explanation"])
        else:
            st.warning(f"{mapping['status']}: {mapping['explanation']}")
        st.json(mapping)
    if ccts_result:
        st.subheader("CCTS GEI result")
        st.json(ccts_result)
        _show_plot(st, plot_ccts_gei(ccts_result))
        _show_plot(st, plot_ccts_gap(ccts_result))
    if pat_result:
        st.subheader("PAT SEC result")
        st.json(pat_result)
        if pat_result["benchmark_status"] in {"TARGET_UNAVAILABLE", "HISTORICAL_CONTEXT_ONLY", "SOURCE_UNVERIFIED"}:
            st.warning(f"{pat_result['benchmark_status']}: no facility-specific PAT target comparison is shown.")
        _show_plot(st, plot_pat_sec(pat_result))
        _show_plot(st, plot_pat_improvement(pat_result))

    if scenario and st.button("Save scenario"):
        scenario_id = save_scenario(scenario)
        st.success(f"Scenario saved with ID {scenario_id}.")

    st.subheader("Compare saved scenarios")
    history = get_scenario_history()
    if len(history) >= 2:
        labels = {row["id"]: (row.get("scenario_name") or f"Scenario {row['id']}") for row in history}
        ids = list(labels)
        a, b = st.columns(2)
        first_id = a.selectbox("Scenario A", ids, format_func=lambda value: f"{labels[value]} (ID {value})")
        second_id = b.selectbox("Scenario B", ids, index=1, format_func=lambda value: f"{labels[value]} (ID {value})")
        if first_id != second_id:
            compared = compare_scenarios(first_id, second_id)
            delta = compared["second_minus_first"]
            st.markdown("**Scope emissions (kg CO2e)**")
            st.json({key: delta.get(key) for key in ["scope_1_kg_co2e", "scope_2_kg_co2e", "total_emissions_kg_co2e"]})
            st.markdown("**CCTS (GEI and indicative gap only)**")
            st.json({key: delta.get(key) for key in ["facility_gei", "ccts_target_gei", "ccts_gei_difference", "ccts_estimated_performance_gap_tco2e"]})
            st.markdown("**PAT (SEC only; separate from GEI)**")
            st.json({key: delta.get(key) for key in ["pat_sec", "pat_baseline_sec", "pat_target_sec", "pat_difference_from_target", "pat_estimated_energy_savings", "pat_estimated_energy_gap"]})
        _show_plot(st, plot_ccts_scenario_history(history))
        _show_plot(st, plot_pat_scenario_history(history))
    else:
        st.info("Save at least two scenarios to compare their separate metrics.")
