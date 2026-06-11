"""Snowflake Task Monitoring — Version 2 UI (V1 screens + Dashboard 1)."""

from __future__ import annotations

import streamlit as st

from app.screens.dashboard import render_dashboard
from app.screens.execution_monitor import render_execution_monitor
from app.ui_components import init_state
from app.ui_control_panel import render_control_panel
from app.ui_theme import THEME_CSS
from app.v2.navigation import render_screen_nav
from app.v2.screens.dashboard1 import render_dashboard1

st.set_page_config(
    page_title="Snowflake Task Monitor V2",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(THEME_CSS, unsafe_allow_html=True)
st.markdown(
    '<div style="font-size:0.68rem;color:#86868b;letter-spacing:0.12em;text-transform:uppercase;margin-bottom:0.25rem;">Version 2</div>',
    unsafe_allow_html=True,
)


def main() -> None:
    init_state()

    with st.sidebar:
        screen = render_screen_nav()
        st.divider()
        cfg = render_control_panel() if screen != "Dashboard 1" else {}

    if screen == "Dashboard 1":
        render_dashboard1()
    elif screen == "Dashboard":
        render_dashboard(cfg)
    else:
        render_execution_monitor(cfg)


if __name__ == "__main__":
    main()
