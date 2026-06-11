"""Snowflake Task Monitoring — multi-screen Streamlit UI."""

from __future__ import annotations

import streamlit as st

from app.screens.dashboard import render_dashboard
from app.screens.execution_monitor import render_execution_monitor
from app.ui_components import init_state
from app.ui_control_panel import render_control_panel
from app.ui_navigation import render_screen_nav
from app.ui_theme import THEME_CSS

st.set_page_config(
    page_title="Snowflake Task Monitor",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(THEME_CSS, unsafe_allow_html=True)


def main() -> None:
    init_state()

    with st.sidebar:
        screen = render_screen_nav()
        st.divider()
        cfg = render_control_panel()

    if screen == "Dashboard":
        render_dashboard(cfg)
    else:
        render_execution_monitor(cfg)


if __name__ == "__main__":
    main()
