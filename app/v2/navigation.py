"""V2 navigation — Dashboard 1 plus V1 screens."""

from __future__ import annotations

import streamlit as st

SCREENS = ("Dashboard 1", "Dashboard", "Execution Monitor")


def render_screen_nav() -> str:
    if "screen" not in st.session_state:
        st.session_state.screen = "Dashboard 1"

    st.markdown('<div class="nav-label">View (V2)</div>', unsafe_allow_html=True)

    if st.button(
        "◆ Dashboard 1",
        key="v2_nav_dashboard1",
        use_container_width=True,
        type="primary" if st.session_state.screen == "Dashboard 1" else "secondary",
    ):
        st.session_state.screen = "Dashboard 1"
        st.rerun()

    col_a, col_b = st.columns(2, gap="small")
    with col_a:
        if st.button(
            "◈ Dashboard",
            key="v2_nav_dashboard",
            use_container_width=True,
            type="primary" if st.session_state.screen == "Dashboard" else "secondary",
        ):
            st.session_state.screen = "Dashboard"
            st.rerun()
    with col_b:
        if st.button(
            "◇ Monitor",
            key="v2_nav_monitor",
            use_container_width=True,
            type="primary" if st.session_state.screen == "Execution Monitor" else "secondary",
        ):
            st.session_state.screen = "Execution Monitor"
            st.rerun()

    return st.session_state.screen
