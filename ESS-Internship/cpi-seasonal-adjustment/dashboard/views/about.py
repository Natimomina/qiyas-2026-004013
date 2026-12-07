import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components import ui  # noqa: E402

ui.setup("Documentation", "System overview, methodology, limitations and version information.")
docs_dir = ui.ROOT / "docs"
tabs = st.tabs(["Overview", "How to use", "Data processing", "Statistical methodology", "Limitations", "Version"])
def show(tab, fn, fallback):
    with tab:
        p = docs_dir / fn
        st.markdown(p.read_text(encoding="utf-8") if p.exists() else fallback)
show(tabs[0], "project_overview.md", "Overview not found.")
show(tabs[1], "user_manual.md", "User manual not found.")
show(tabs[2], "extraction_methodology.md", "Not found.")
show(tabs[3], "seasonal_adjustment_methodology.md", "Not found.")
show(tabs[4], "limitations.md", "Not found.")
with tabs[5]:
    st.markdown("**CPI Seasonal Adjustment System** version 0.1.0 (offline, local). Experimental software. Not an official ESS product.")
