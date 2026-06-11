"""Shared UI render helpers."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st


def init_state() -> None:
    defaults = {
        "logs": [],
        "stages": [],
        "summary": None,
        "task_rows": [],
        "tile_metrics": {"running": 0, "successful": 0, "failed": 0, "dq_pass": 0, "dq_fail": 0},
        "running": False,
        "active_task_keys": [],
        "current_task_key": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def append_log(entry: dict[str, Any]) -> None:
    st.session_state.logs.append(entry)


def badge(status: str) -> str:
    s = str(status).upper()
    if s in {"SUCCESS", "COMPLETED", "STEP_PASSED", "PASS", "SUCCEEDED", "SUCCESSFUL"}:
        return '<span class="badge badge-success">PASS</span>'
    if s in {"FAIL", "FAILED", "ERROR", "NOT_RUN_TODAY"}:
        return '<span class="badge badge-fail">FAIL</span>'
    if s in {"SKIPPED", "INCOMPLETE", "WAITING", "WARN", "PENDING"}:
        return '<span class="badge badge-warn">PENDING</span>'
    if s == "RUNNING":
        return '<span class="badge badge-running">RUNNING</span>'
    return f'<span class="badge badge-info">{status}</span>'


def _logs_html() -> str:
    if not st.session_state.logs:
        return '<div class="terminal-log empty-state">Waiting for activity — click ▶ RUN to start</div>'
    lines = []
    for e in st.session_state.logs:
        lvl = e.get("level", "INFO").lower()
        cls = {"info": "log-info", "success": "log-success", "warn": "log-warn", "error": "log-error"}.get(lvl, "log-info")
        ts = e.get("ts", "")
        msg = e.get("message", "")
        lines.append(f'<div><span class="log-ts">[{ts}]</span><span class="{cls}">{msg}</span></div>')
    return '<div class="terminal-log">' + "".join(lines) + "</div>"


def render_logs() -> None:
    st.markdown(_logs_html(), unsafe_allow_html=True)


def _stages_html(stages: list[dict[str, Any]]) -> str:
    if not stages:
        return '<div class="stage-card wait"><div class="stage-title">No stages yet</div><div class="stage-meta">Run a pipeline to see stage results here</div></div>'
    cards = []
    for stage in stages:
        action = stage.get("action", "")
        status = stage.get("status") or ("PASS" if stage.get("executed_today") else stage.get("message", "PENDING"))
        card_cls = "stage-card"
        if str(status).upper() in {"SUCCESS", "PASS"} or stage.get("validation_passed"):
            card_cls += " pass"
        elif str(status).upper() in {"FAIL", "ERROR", "FAILED"}:
            card_cls += " fail"
        elif str(status).upper() in {"SKIPPED", "INCOMPLETE"}:
            card_cls += " skip"
        else:
            card_cls += " wait"

        title = stage.get("step") or stage.get("task_key", "Stage")
        meta_parts = [f"Task: {stage.get('task_key', '—')}", f"Action: {action}"]
        if stage.get("message"):
            meta_parts.append(str(stage.get("message")))
        if stage.get("dqm_executed") is not None:
            meta_parts.append(f"DQM: {stage.get('dqm_pass')}/{stage.get('dqm_executed')} pass")

        cards.append(
            f'<div class="{card_cls}">'
            f'<div class="stage-title">{title} {badge(str(status))}</div>'
            f'<div class="stage-meta">{" · ".join(meta_parts)}</div>'
            f"</div>"
        )
    return "".join(cards)


def render_stages(stages: list[dict[str, Any]]) -> None:
    st.markdown(_stages_html(stages), unsafe_allow_html=True)


def render_summary(summary: dict[str, Any] | None) -> None:
    if not summary:
        return
    status = summary.get("overall_status", "UNKNOWN")
    banner_cls = "summary-banner"
    if status == "SUCCESS":
        banner_cls += " success"
    elif status == "FAIL":
        banner_cls += " fail"
    else:
        banner_cls += " incomplete"

    st.markdown(
        f'<div class="{banner_cls}">'
        f'<div class="summary-label">Final Summary</div>'
        f'<div class="summary-status">{status}</div>'
        f'<div class="summary-meta">'
        f'{"Force test" if summary.get("force_test") else "Production"} · {len(summary.get("steps", []))} stages</div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def render_metric_tiles(metrics: dict[str, int]) -> None:
    tiles = [
        ("Tasks Running", metrics.get("running", 0), "cyan", "metric-value cyan"),
        ("Successful Tasks", metrics.get("successful", 0), "green", "metric-value green"),
        ("Failed Tasks", metrics.get("failed", 0), "pink", "metric-value pink"),
        ("DQ All Passed", metrics.get("dq_pass", 0), "green", "metric-value green"),
        ("DQ Failed", metrics.get("dq_fail", 0), "yellow", "metric-value yellow"),
    ]
    parts = ['<div class="metrics-row">']
    for label, value, tile_cls, val_cls in tiles:
        parts.append(
            f'<div class="metric-tile {tile_cls}">'
            f'<div class="metric-label">{label}</div>'
            f'<div class="{val_cls}">{value}</div>'
            f"</div>"
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_task_rows(task_rows: list[dict[str, Any]]) -> None:
    if not task_rows:
        st.markdown(
            '<div class="task-row pending"><div class="task-row-title">No task data yet — click ▶ RUN</div></div>',
            unsafe_allow_html=True,
        )
        return

    parts = []
    for row in task_rows:
        es = str(row.get("execution_status", "PENDING")).upper()
        ds = str(row.get("dq_status", "PENDING")).upper()
        row_cls = "task-row"
        if es == "RUNNING":
            row_cls += " running"
        elif ds == "PASS" and es in {"SUCCEEDED", "SUCCESSFUL"}:
            row_cls += " success"
        elif ds == "FAIL" or es in {"FAILED", "FAIL", "NOT_RUN_TODAY"}:
            row_cls += " fail"
        elif ds == "SKIPPED":
            row_cls += " skip"
        else:
            row_cls += " pending"

        dq_detail = "—"
        if row.get("dq_executed") is not None:
            dq_detail = f"{row.get('dq_pass', 0)}/{row.get('dq_executed', 0)} pass · {row.get('dq_fail', 0)} fail"

        failure_html = ""
        if row.get("failure_reason"):
            failure_html = f'<div class="task-failure">⚠ {row["failure_reason"][:300]}</div>'

        parts.append(
            f'<div class="{row_cls}">'
            f'<div class="task-row-header">'
            f'<div class="task-row-title">{row.get("task_key")} '
            f'<span class="task-name-muted">({row.get("task_name")})</span></div>'
            f"{badge(es)} {badge(ds)}"
            f"</div>"
            f'<div class="task-row-grid">'
            f'<div><strong>Execution</strong>{row.get("execution_status", "—")}</div>'
            f'<div><strong>DQ Checks</strong>{dq_detail}</div>'
            f'<div><strong>Start</strong>{row.get("start_time", "—")}</div>'
            f'<div><strong>End</strong>{row.get("end_time", "—")}</div>'
            f'<div><strong>Duration</strong>{row.get("duration", "—")}</div>'
            f'<div><strong>DQ Status</strong>{row.get("dq_status", "—")}</div>'
            f"</div>"
            f"{failure_html}"
            f"</div>"
        )
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_raw_json(summary: dict[str, Any] | None) -> None:
    if summary:
        with st.expander("Raw JSON output"):
            st.code(json.dumps(summary, indent=2, default=str), language="json")
