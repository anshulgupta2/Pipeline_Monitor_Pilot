"""Button-based screen navigation for the sidebar."""

from __future__ import annotations

import streamlit as st

SCREENS = ("Dashboard", "Execution Monitor")


def render_screen_nav() -> str:
    if "screen" not in st.session_state:
        st.session_state.screen = "Dashboard"

    st.markdown('<div class="nav-label">View</div>', unsafe_allow_html=True)
    col_a, col_b = st.columns(2, gap="small")

    with col_a:
        dash_active = st.session_state.screen == "Dashboard"
        if st.button(
            "◈ Dashboard",
            key="nav_dashboard",
            use_container_width=True,
            type="primary" if dash_active else "secondary",
        ):
            st.session_state.screen = "Dashboard"
            st.rerun()

    with col_b:
        mon_active = st.session_state.screen == "Execution Monitor"
        if st.button(
            "◆ Monitor",
            key="nav_monitor",
            use_container_width=True,
            type="primary" if mon_active else "secondary",
        ):
            st.session_state.screen = "Execution Monitor"
            st.rerun()

    return st.session_state.screen
