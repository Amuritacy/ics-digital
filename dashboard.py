"""
Streamlit dashboard for the ICS.

Run with:
    streamlit run dashboard.py

Provides an interactive view of the control portfolio, residual risk,
open deficiencies, and the management summary - the kind of surface a
compliance team would take into an audit committee.
"""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from ics_system import assessment, database as db, reporting


# ---------------------------------------------------------------------------
# Page configuration.
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="ICS Digital",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ Internal Control System")
st.caption("COSO 2013 aligned - controls, risks, testing, deficiencies.")


# ---------------------------------------------------------------------------
# Sidebar: database initialisation helpers.
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Database")
    st.write(f"Using `{db.DEFAULT_DB_PATH}`.")

    if st.button("Initialise schema"):
        db.init_db()
        st.success("Schema created.")

    if st.button("Load sample data"):
        from ics_system.seed_data import seed
        seed()
        st.success("Sample data loaded. Refresh the page.")


# ---------------------------------------------------------------------------
# Portfolio KPIs.
# ---------------------------------------------------------------------------

kpis = assessment.portfolio_kpis()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Controls", kpis["control_count"], f"{kpis['key_control_count']} key")
k2.metric("Mean effectiveness", f"{kpis['mean_effectiveness']:.0%}")
k3.metric("Tests current", f"{kpis['pct_tests_current']}%")
k4.metric(
    "Open deficiencies",
    kpis["open_deficiencies"],
    f"{kpis['material_weaknesses']} material",
    delta_color="inverse",
)

st.divider()


# ---------------------------------------------------------------------------
# Tabs.
# ---------------------------------------------------------------------------

tab_controls, tab_risks, tab_deficiencies, tab_report = st.tabs(
    ["Controls", "Residual risk", "Deficiencies", "Management summary"]
)

# --- Controls -------------------------------------------------------------
with tab_controls:
    controls = db.fetch_all("controls")
    if not controls:
        st.info("No controls loaded. Use the sidebar to seed sample data.")
    else:
        enriched = []
        for c in controls:
            score = assessment.effectiveness_score(c["id"])
            enriched.append({
                "ID": c["id"],
                "Title": c["title"],
                "COSO": c["coso_component"],
                "Type": c["control_type"],
                "Nature": c["control_nature"],
                "Frequency": c["frequency"],
                "Owner": c["owner"],
                "Key": "★" if c["key_control"] else "",
                "Effectiveness": round(score, 2),
                "Rating": assessment.effectiveness_rating(score),
                "Test current": "✓" if assessment.is_test_current(c) else "⚠",
            })
        st.dataframe(pd.DataFrame(enriched), use_container_width=True, hide_index=True)

# --- Residual risk --------------------------------------------------------
with tab_risks:
    risks = db.fetch_all("risks")
    if not risks:
        st.info("No risks in the register.")
    else:
        residuals = [assessment.residual_risk(r) for r in risks]
        df = pd.DataFrame(residuals).sort_values(
            "residual_score", ascending=False
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

# --- Deficiencies ---------------------------------------------------------
with tab_deficiencies:
    deficiencies = db.fetch_all("deficiencies")
    if not deficiencies:
        st.info("No deficiencies recorded.")
    else:
        st.dataframe(pd.DataFrame(deficiencies), use_container_width=True, hide_index=True)

# --- Management summary ---------------------------------------------------
with tab_report:
    st.markdown(reporting.management_summary())
    st.download_button(
        "Download report (Markdown)",
        data=reporting.management_summary(),
        file_name=f"ics_report_{date.today().isoformat()}.md",
        mime="text/markdown",
    )
