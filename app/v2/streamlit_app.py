"""Snowflake Task Monitoring — Version 2 UI."""

from __future__ import annotations

import streamlit as st

from app.ui_theme import THEME_CSS
from app.v2.components.chat_panel import init_chat_state, render_chat_panel
from app.v2.navigation import render_screen_nav
from app.v2.screens.graph import render_graph
from app.v2.screens.monitor import render_monitor
from app.v2.theme import V2_THEME_CSS

st.set_page_config(
    page_title="Snowflake Task Monitor V2",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(THEME_CSS + V2_THEME_CSS, unsafe_allow_html=True)


def _render_with_chat(render_fn) -> None:
    init_chat_state()
    minimized = st.session_state.get("v2_chat_minimized", False)

    if minimized:
        main_col, btn_col = st.columns([24, 1])
        with main_col:
            render_fn()
        with btn_col:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("💬", key="v2_chat_expand", help="Open chat"):
                st.session_state.v2_chat_minimized = False
                st.rerun()
    else:
        main_col, chat_col = st.columns([2.4, 1], gap="small")
        with main_col:
            render_fn()
        with chat_col:
            render_chat_panel()


def main() -> None:
    with st.sidebar:
        screen = render_screen_nav()

    if screen == "Monitor":
        _render_with_chat(render_monitor)
    else:
        render_graph()


if __name__ == "__main__":
    main()
