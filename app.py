"""EmmiSense industrial sustainability analytics application."""
from __future__ import annotations

import streamlit as st

from components.ui import apply_branding


def main() -> None:
    st.set_page_config(page_title="EmmiSense | Sustainability Analytics", page_icon="🌱", layout="wide")
    apply_branding(st)
    pages = [
        st.Page("pages/1_Overview.py", title="Overview", icon="📊", default=True),
        st.Page("pages/2_Facility_Inputs.py", title="Facility Inputs", icon="🏭"),
        st.Page("pages/3_Solar_Forecasting.py", title="Solar Forecasting", icon="☀️"),
        st.Page("pages/4_Emissions_Analysis.py", title="Emissions Analysis", icon="🌿"),
        st.Page("pages/5_CCTS_Compliance.py", title="CCTS Compliance", icon="🏛️"),
        st.Page("pages/6_PAT_Benchmarking.py", title="BEE PAT Benchmarking", icon="⚙️"),
        st.Page("pages/7_Scenario_History.py", title="Scenario History", icon="🗂️"),
    ]
    navigation = st.navigation(pages, position="sidebar", expanded=True)
    with st.sidebar:
        st.markdown("<div class='brand-mark'>EMMISENSE</div><div class='brand-sub'>INDUSTRIAL SUSTAINABILITY</div>", unsafe_allow_html=True)
        st.divider()
        st.caption("Decision support only · source and data limits are shown on each page.")
    navigation.run()


if __name__ == "__main__":
    main()
