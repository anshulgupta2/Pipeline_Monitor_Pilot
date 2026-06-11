# UI Versions

## Version 1 (original — frozen)

Pipeline control UI with Dashboard and Execution Monitor.

| Item | Value |
|------|-------|
| Entry | `app/streamlit_app.py` |
| Launch | `.\run_ui.ps1` or `.\run_ui_v1.ps1` |
| URL | http://localhost:8501 |

**Screens:** Dashboard · Execution Monitor

Version 1 code lives under `app/` (screens, components, theme). Do not break V1 when editing V2.

---

## Version 2 (new features)

Extends V1 with **Dashboard 1** — Snowflake task history explorer.

| Item | Value |
|------|-------|
| Entry | `app/v2/streamlit_app.py` |
| Launch | `.\run_ui_v2.ps1` |
| URL | http://localhost:8502 |

**Screens:**
- **Dashboard 1** — filters (Task Name, Status, Scheduled Date), summary tiles, results table
- **Dashboard** — same as V1
- **Execution Monitor** — same as V1

Both versions can run at the same time (different ports).

---

## Dashboard 1 data source

Queries `SNOWFLAKE.ACCOUNT_USAGE.TASK_HISTORY` (last 2 months) plus scheduled future tasks via `INFORMATION_SCHEMA.TASK_HISTORY`, filtered to `CPH_DB_PROD` and `TASK%` names (from `configs/task_policy.yaml`).

Filters apply client-side after load. Default scheduled date is **today**.
