"""Shared UI helpers: styling, KPI cards, banners, data loading."""
from __future__ import annotations

import sys
from contextlib import contextmanager
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from cpi_sa.database.store import Store  # noqa: E402
from cpi_sa.pipeline import consolidate_latest  # noqa: E402

CSS = (ROOT / "dashboard" / "styles" / "theme.css").read_text(encoding="utf-8")
PALETTE = {"general": "#0F766E", "food": "#B7791F", "non_food": "#3B5B8C", "other": "#7A8B99"}
INDICATOR_LABELS = {"general": "General CPI", "food": "Food CPI", "non_food": "Non-food CPI", "component": "Expenditure group"}
MEASURE_LABELS = {"yoy_inflation_pct": "Year-on-year inflation (%)", "mom_inflation_pct": "Month-on-month inflation (%)",
                  "ma12_cpi_index": "12-month moving-average CPI index", "ma12_inflation_pct": "12-month average inflation (%)",
                  "weight_pct": "Weight in CPI (%)", "fy_average_inflation_pct": "Fiscal-year average inflation (%)"}
ITEM_LABELS = {"food_total": "Food and non-alcoholic beverages", "bread_cereals": "Bread and cereals", "vegetables": "Vegetables",
               "other_food_products": "Other food products", "non_alcoholic_beverage": "Non-alcoholic beverages", "meat": "Meat",
               "nonfood_total": "Non-food (total)", "housing_water_energy": "Housing, water, electricity, gas and fuels",
               "clothing_footwear": "Clothing and footwear", "restaurants_hotels": "Restaurants and hotels",
               "alcohol_tobacco": "Alcoholic beverages and tobacco", "furnishings_household": "Furnishings, household equipment"}


def setup(title: str, subtitle: str = ""):
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)
    st.title(title)
    if subtitle:
        st.markdown(f"<div class='page-sub'>{subtitle}</div>", unsafe_allow_html=True)


def kpi_row(items: list[tuple[str, str, str]]):
    cols = st.columns(len(items))
    for c, (label, value, hint) in zip(cols, items):
        c.markdown(f"<div class='kpi'><div class='label'>{label}</div><div class='value'>{value}</div>"
                   f"<div class='hint'>{hint}</div></div>", unsafe_allow_html=True)


def banner(kind: str, text: str):
    st.markdown(f"<div class='banner {kind}'>{text}</div>", unsafe_allow_html=True)


def empty_state(title: str, message: str):
    st.markdown(f"<div class='empty'><h4>{title}</h4>{message}</div>", unsafe_allow_html=True)


def pill(text: str, kind: str = "grey") -> str:
    return f"<span class='pill {kind}'>{text}</span>"


@contextmanager
def open_store():
    s = Store()
    try:
        yield s
    finally:
        s.close()


def load_all() -> dict:
    """Load everything the pages need in one short database session."""
    with open_store() as s:
        eff = s.effective_observations()
        docs = s.documents()
        iss = s.issues()
        runs = s.df("SELECT * FROM adjustment_runs ORDER BY created_at DESC")
    usable = eff[eff.review_status != "reject"]
    cons = consolidate_latest(usable) if not usable.empty else pd.DataFrame()
    return dict(eff=eff, docs=docs, issues=iss, cons=cons, runs=runs)


def label(ind: str, meas: str, item: str = "") -> str:
    base = ITEM_LABELS.get(item) if item else INDICATOR_LABELS.get(ind, ind)
    return f"{base}: {MEASURE_LABELS.get(meas, meas)}"


def plotly_layout(fig, height: int = 380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="#FFFFFF", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Segoe UI, Inter, sans-serif", color="#1B2733"), legend=dict(orientation="h", y=-0.2),
                      hovermode="x unified")
    fig.update_xaxes(showgrid=False, linecolor="#CFCDC5")
    fig.update_yaxes(gridcolor="#ECEAE3", zeroline=False)
    return fig
