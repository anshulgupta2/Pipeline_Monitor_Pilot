"""V2 Graph screen placeholder."""

from __future__ import annotations

import streamlit as st


def render_graph() -> None:
    st.markdown(
        '<div class="v2-hero-wrap">'
        '<div class="v2-hero-title">Graph</div>'
        '<div class="v2-hero-sub">Pipeline visualizations · Coming soon</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        st.info("Graph screen is under development.")
