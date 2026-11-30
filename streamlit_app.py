"""Streamlit dashboard: published provider accuracy reports and the forecast model.

Run from the repository root:

    streamlit run streamlit_app.py
"""
import streamlit as st

st.set_page_config(page_title="Forecast Accuracy", page_icon="🌡️", layout="wide")

st.navigation([
    st.Page("app_pages/provider_accuracy.py", title="Provider accuracy", icon=":material/leaderboard:",
            default=True),
    st.Page("app_pages/model_dashboard.py", url_path="forecast_model", title="Forecast model", icon=":material/model_training:"),
]).run()
