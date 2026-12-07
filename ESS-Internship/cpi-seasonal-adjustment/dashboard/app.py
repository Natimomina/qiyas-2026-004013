"""CPI Seasonal Adjustment: main entry. Run with:  streamlit run dashboard/app.py"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

st.set_page_config(page_title="CPI Seasonal Adjustment | ESS", page_icon=":material/insights:", layout="wide")

pages = {
    "Analytics": [
        st.Page("views/overview.py", title="Overview", icon=":material/dashboard:", default=True),
        st.Page("views/analysis.py", title="CPI analysis", icon=":material/show_chart:"),
        st.Page("views/seasonal.py", title="Seasonal adjustment", icon=":material/waves:"),
    ],
    "Data pipeline": [
        st.Page("views/documents.py", title="Documents", icon=":material/upload_file:"),
        st.Page("views/extraction.py", title="Extraction and review", icon=":material/table_view:"),
        st.Page("views/validation.py", title="Validation", icon=":material/fact_check:"),
    ],
    "Output": [
        st.Page("views/reports.py", title="Reports and downloads", icon=":material/download:"),
        st.Page("views/about.py", title="Documentation", icon=":material/menu_book:"),
    ],
}
st.navigation(pages).run()
