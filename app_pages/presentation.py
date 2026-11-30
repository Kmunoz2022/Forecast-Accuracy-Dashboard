"""Shared visual styling for the two Streamlit pages."""
from __future__ import annotations

import altair as alt
import streamlit as st

INK = "#18383b"
TEAL = "#08746e"
WARM = "#ab532b"
COOL = "#426f90"
PALE = "#bed9d4"
GRID = "#dce5e2"


def report_header(container, *, context: str, title: str, description: str) -> None:
    with container:
        st.caption(context)
        st.title(title, anchor=False)
        st.write(description)


def temperature_control(column, *, key: str) -> str:
    return column.radio("Temperature", ("high", "low"), format_func=str.title, horizontal=True, key=key)


def show_chart(chart: alt.TopLevelMixin) -> None:
    chart = (chart.configure(background="transparent", font="DM Sans")
             .configure_view(stroke=None)
             .configure_axis(domain=False, tickSize=0, gridColor=GRID, gridDash=[2, 4],
                             labelColor="#40595b", labelFontSize=12, labelPadding=7,
                             titleColor=INK, titleFontSize=12, titlePadding=10)
             .configure_legend(labelColor=INK, labelFontSize=12, titleColor=INK))
    st.altair_chart(chart, width="stretch", theme=None)
