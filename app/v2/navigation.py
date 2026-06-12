"""V2 navigation — Monitor and Graph only."""

from __future__ import annotations

import streamlit as st

SCREENS = ("Monitor", "Graph")


def render_screen_nav() -> str:
    if "screen" not in st.session_state or st.session_state.screen not in SCREENS:
        st.session_state.screen = "Monitor"

    st.markdown('<div class="nav-label">Screens</div>', unsafe_allow_html=True)
    col_a, col_b = st.columns(2, gap="small")

    with col_a:
        if st.button(
            "◆ Monitor",
            key="v2_nav_monitor",
            use_container_width=True,
            type="primary" if st.session_state.screen == "Monitor" else "secondary",
        ):
            st.session_state.screen = "Monitor"
            st.rerun()

    with col_b:
        if st.button(
            "◇ Graph",
            key="v2_nav_graph",
            use_container_width=True,
            type="primary" if st.session_state.screen == "Graph" else "secondary",
        ):
            st.session_state.screen = "Graph"
            st.rerun()

    return st.session_state.screen
