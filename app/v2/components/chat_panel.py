"""Cursor-style LLM chat panel for V2."""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.config.settings import settings

SKILLS: dict[str, str] = {
    "General Assistant": "Answer questions about Snowflake task monitoring, pipelines, and DQ workflows.",
    "RCA Analysis": "Perform root cause analysis on task failures using error details and check outcomes.",
    "Task Status": "Explain task execution states, scheduling, and Snowflake TASK_HISTORY semantics.",
    "DQ Validation": "Help interpret DQM/DQ check results, pass/fail rules, and remediation steps.",
}


def _llm_options() -> dict[str, str]:
    llm = settings.llm
    return {
        f"Strong — {llm.MODEL}": "strong",
        f"Fast — {llm.MODEL_FAST}": "fast",
    }


def init_chat_state() -> None:
    defaults: dict[str, Any] = {
        "v2_chat_messages": [],
        "v2_chat_skill": "General Assistant",
        "v2_chat_model": "strong",
        "v2_chat_minimized": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _invoke_llm(prompt: str, *, use_strong: bool, skill: str) -> str:
    skill_context = SKILLS.get(skill, SKILLS["General Assistant"])
    system = (
        f"You are a Snowflake pipeline monitoring assistant.\n"
        f"Active skill: {skill}\n{skill_context}\n"
        "Be concise, technical, and actionable."
    )
    try:
        from src.integrations.llm_provider import get_llm

        llm = get_llm(strong=use_strong)
        response = llm.invoke(
            [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ]
        )
        return str(getattr(response, "content", response))
    except Exception as exc:
        return f"LLM unavailable: {exc}. Check LLM_API_KEY and network in .env."


def render_chat_panel() -> None:
    init_chat_state()

    st.markdown('<div class="chat-panel">', unsafe_allow_html=True)

    hdr_l, hdr_r = st.columns([4, 1])
    with hdr_l:
        st.markdown('<div class="chat-header">Assistant</div>', unsafe_allow_html=True)
    with hdr_r:
        if st.button("-", key="v2_chat_minimize", help="Minimize chat"):
            st.session_state.v2_chat_minimized = True
            st.rerun()

    options = _llm_options()
    labels = list(options.keys())
    selected_model_label = st.selectbox("Model", labels, key="v2_chat_model_select")
    st.session_state.v2_chat_model = options[selected_model_label]

    st.session_state.v2_chat_skill = st.selectbox(
        "Skill",
        list(SKILLS.keys()),
        key="v2_chat_skill_select",
    )

    with st.expander("Available skills"):
        for name, desc in SKILLS.items():
            st.markdown(f"**{name}** — {desc}")

    st.markdown('<div class="chat-messages">', unsafe_allow_html=True)
    for msg in st.session_state.v2_chat_messages:
        role = msg.get("role", "assistant")
        content = msg.get("content", "")
        st.markdown(
            f'<div class="chat-msg {role}">'
            f'<div class="chat-msg-role">{role}</div>'
            f"{content}"
            f"</div>",
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)

    user_input = st.chat_input("Ask anything about tasks, DQ, or failures...", key="v2_chat_input")
    if user_input:
        st.session_state.v2_chat_messages.append({"role": "user", "content": user_input})
        reply = _invoke_llm(
            user_input,
            use_strong=st.session_state.v2_chat_model == "strong",
            skill=st.session_state.v2_chat_skill,
        )
        st.session_state.v2_chat_messages.append({"role": "assistant", "content": reply})
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
