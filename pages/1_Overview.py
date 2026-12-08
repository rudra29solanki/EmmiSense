from __future__ import annotations

import json
import streamlit as st

from config import BENCHMARK_DIR, MODELS_DIR
from components.state import initialize
from components.ui import page_header
from modules.database import get_scenario_history

initialize(st)
page_header(st, "Industrial sustainability, in one workspace", "Operational inputs, renewable forecasting, emissions, and source-aware regulatory comparisons.", "EMMISENSE · OVERVIEW")
st.markdown("EmmiSense supports facility teams with traceable calculations and scenario analysis. Results depend on supplied operating data and source-backed factors; regulatory tools do not issue credits or determine legal compliance.")
try:
    metadata = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))
    model_status = "Restored XGBoost model available" if metadata.get("status") == "trained_artifact" else "Model status needs review"
except (OSError, json.JSONDecodeError):
    model_status = "Solar model unavailable"
try:
    ccts_count = len(json.loads((BENCHMARK_DIR / "ccts_targets.json").read_text(encoding="utf-8"))["records"])
except (OSError, json.JSONDecodeError, KeyError):
    ccts_count = 0
try:
    pat = json.loads((BENCHMARK_DIR / "bee_pat_benchmarks.json").read_text(encoding="utf-8"))
    pat_count = sum(bool(row.get("mapping_eligible")) for row in pat["records"])
except (OSError, json.JSONDecodeError, KeyError):
    pat_count = 0
cols = st.columns(4)
cols[0].metric("Solar forecasting", model_status)
cols[1].metric("Verified CCTS rows", f"{ccts_count}", help="Partial, entity-specific schedule extract; registry coverage is not sector-wide.")
cols[2].metric("PAT facility benchmarks", f"{pat_count}", help="An anonymized historical row is not eligible for facility mapping.")
cols[3].metric("Saved scenarios", len(get_scenario_history()))
st.subheader("System modules")
cards = st.columns(3)
cards[0].markdown("**Solar forecasting**\n\nRestored XGBoost model. One-step forecasts require user-supplied weather and observed generation lags.")
cards[1].markdown("**Emissions analysis**\n\nUses the shared emissions functions. Verified factors are not currently bundled; user-supplied or explicitly illustrative modes are distinguished.")
cards[2].markdown("**CCTS and BEE PAT**\n\nCCTS targets are exact entity/product/year matches. PAT SEC remains separate from CCTS GEI; unavailable benchmarks remain unavailable.")
history = get_scenario_history(limit=5)
st.subheader("Recent saved scenarios")
if history:
    st.dataframe([{"ID": row["id"], "Scenario": row.get("scenario_name"), "Created": row.get("created_at"),
                   "Facility": row.get("metadata", {}).get("facility_name"),
                   "Total emissions (kg CO₂e)": row.get("total_emissions_kg_co2e")} for row in history],
                 use_container_width=True, hide_index=True)
else:
    st.info("No scenarios have been saved yet. Start on Facility Inputs, calculate the relevant results, then save from Scenario History.")
st.caption("Overview KPIs are limited to system readiness and saved-record counts. Facility emissions or performance are shown only after user data is entered and calculated.")
