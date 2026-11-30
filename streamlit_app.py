"""Streamlit dashboard for provider verification and historical model evaluation."""
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Forecast Accuracy", page_icon=":material/air:", layout="wide")
st.html(Path(__file__).resolve().parent / ".streamlit/dashboard.css")

pages = [
    st.Page("app_pages/provider_accuracy.py", title="Provider accuracy", icon=":material/leaderboard:", default=True),
    st.Page("app_pages/model_dashboard.py", url_path="forecast_model", title="Forecast model", icon=":material/query_stats:"),
]
current = st.navigation(pages, position="hidden")

with st.container(key="masthead", horizontal=True, vertical_alignment="center"):
    with st.container(key="wordmark"):
        st.markdown(":material/air: **Forecast Accuracy**")
    for page in pages:
        key = "nav_current" if page.url_path == current.url_path else f"nav_{page.url_path or 'ranking'}"
        with st.container(key=key):
            st.page_link(page)

current.run()

st.divider()
repo = "https://github.com/ZerroCode/Forecast-Accuracy-Dashboard"
with st.container(key="site_footer", horizontal=True):
    st.markdown(f"[Scoring guide]({repo}/blob/main/docs/reports-and-scoring.md)", width="content")
    st.markdown(f"[Model methodology]({repo}/blob/main/docs/model-evaluation.md)", width="content")
    st.markdown(f"[Data sources and attribution]({repo}/blob/main/data/README.md)", width="content")
