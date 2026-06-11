# Snowflake Agentic Task Monitoring

Monitoring framework for Snowflake task chains with parallel DQ/test validation, human-approved rollback, downstream termination/suspension, and RCA generation.

## What It Does

- Polls `INFORMATION_SCHEMA.TASK_HISTORY` for near-real-time terminal task events.
- Runs configured DQ/test bundles after parent task success.
- Applies rerun policy for failed checks.
- Opens incidents on critical check failures.
- Detects downstream impact (completed/in-progress child tasks).
- Requests human approval before Time Travel rollback.
- Executes rollback and terminates/suspends downstream tasks after approval.
- Generates RCA summary and fix recommendation.
- Sends structured notifications and persists incident audit trail.

## Project Layout

- `src/orchestrator/` – polling/event loop/decision engine
- `src/agents/` – DQ, tests, rerun, rollback, termination, notification, RCA skills
- `src/integrations/` – Snowflake, LLM, approval gateway, session helpers
- `src/state/` – idempotency cursor + incident persistence
- `configs/` – task/check/rollback policies
- `tests/` – simulation and policy tests

## Setup (Windows - recommended)

Use the project virtual environment (no global `pip` needed):

```powershell
cd "c:\Users\EHPZK\OneDrive - Bayer\Personal Data\bayer\project\Snowflake Task Monitoring"
.\setup.ps1
```

Or double-click `setup.bat`.

Then activate venv:

```powershell
.\.venv\Scripts\Activate.ps1
```

Copy env file and fill Snowflake credentials:

```powershell
copy .env.example .env
```

Install (if not using setup.ps1):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run one cycle:

```powershell
.\.venv\Scripts\python.exe -m src.main --scheduled --once
```

Or use helper script:

```powershell
.\run_scheduled.ps1 --once
```

Run daemon:

```powershell
.\run_scheduled.ps1
```

### Pipeline monitor (scalable - recommended)

Define ordered tasks in `configs/task_policy.yaml`:

```yaml
pipelines:
  LYNKUET_LAAD_PIPELINE:
    enabled: true
    execution_order:
      - TASK_IQVIA_LAAD_L1
      - TASK_IQVIA_LAAD_L2
      - TASK_IQVIA_LAAD_L3

pipeline_tasks:
  TASK_IQVIA_LAAD_L1:
    task_name: TASK_PROC_IQVIA_LAAD_EZN_WEEKLY_L1
    on_success:
      type: dqm_procedure
      call_sql: |
        CALL ...
```

The monitor checks tasks **in order**:
1. Task 1 status → run DQs → must pass
2. Task 2 status → run DQs → must pass
3. ... continues through the list

Run all enabled pipelines:

```powershell
.\.venv\Scripts\python.exe -m src.main --scheduled --once
```

Run one specific pipeline:

```powershell
.\.venv\Scripts\python.exe -m src.main --scheduled --pipeline LYNKUET_LAAD_PIPELINE --once
```

## Streamlit UI (Luxury Terminal Theme)

Launch the visual control center:

```powershell
.\run_ui.ps1
```

Or double-click `run_ui.bat`. Open **http://localhost:8501** in your browser.

### UI modes
- **End-to-End Pipeline** — run all tasks in order with live logs + stage cards + summary
- **Single Step** — check task status or run DQM for one task (test/production)
- **Production Monitor** — one poll cycle via `PipelineMonitor`

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Polls `TASK_PROC_IQVIA_LAAD_EZN_WEEKLY_L1` for today's success using `ACCOUNT_USAGE.TASK_HISTORY`, then runs:

```sql
CALL CPH_DB_PROD.MODEL_V2.run_dqm_validation(
  'CPH_DB_PROD.MODEL_V2.CONFIG_LYNKUET',
  '1,2',
  'Lynkuet LAAD',
  'LYNKUET_LAAD_DQ_RESULT'
);
```

Run scheduled mode (polls every 5 minutes by default after Friday 17:00 IST):

```bash
python -m src.main --scheduled
```

Single poll (debug):

```bash
python -m src.main --scheduled --once
```

## Human-In-The-Loop Rollback

When failures occur and downstream impact is detected:

1. Incident is created and notified.
2. Approval prompt appears (CLI mode) before rollback.
3. If approved, Time Travel rollback executes for mapped tables.
4. Downstream tasks are suspended/terminated.
5. Incident timeline is persisted in `state/incidents.json`.





Execution Steps
------------------------------------------------------------

1) Open terminal and go to project folder
cd "c:\Users\EHPZK\OneDrive - Bayer\Personal Data\bayer\project\Snowflake Task Monitoring"
2) Activate virtual environment
.\.venv\Scripts\Activate.ps1
If you get an execution policy error:

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
You should see (.venv) in your prompt.

Alternative (no activation needed): use .\.venv\Scripts\python.exe directly in every command below.

3) Confirm .env has Snowflake credentials
notepad .env
Ensure these are filled:

SNOWFLAKE_USER=...
SNOWFLAKE_PASSWORD=...
SNOWFLAKE_ACCOUNT=...
SNOWFLAKE_WAREHOUSE=...
SNOWFLAKE_DATABASE=CPH_DB_PROD
SNOWFLAKE_SCHEMA=MODEL_V2

4) Step 1 — Check Task 1 status (did it run today?)
python -m src.main --check-task TASK_IQVIA_LAAD_L1
Expected outputs:

Task executed today → proceed normally
Task not executed today → shows last execution date + last status

5) Step 2 — Run Task 1 DQs (only if Task 1 succeeded today)
python -m src.main --run-dq TASK_IQVIA_LAAD_L1
If Task 1 did not run today and you still want to test DQM:

python -m src.main --run-dq TASK_IQVIA_LAAD_L1 --force-test

6) Step 3 — Check Task 2 status
python -m src.main --check-task TASK_IQVIA_LAAD_L2

7) Step 4 — Run Task 2 DQs
Normal mode (Task 2 must have succeeded today):

python -m src.main --run-dq TASK_IQVIA_LAAD_L2
Test mode (bypass pipeline gates):

python -m src.main --run-dq TASK_IQVIA_LAAD_L2 --force-test

8) Optional — Run full pipeline monitor (automatic ordered flow)
Single poll:

python -m src.main --scheduled --once
Continuous polling (Friday after 5pm IST, every 5 min):

python -m src.main --scheduled
Specific pipeline only:

python -m src.main --scheduled --pipeline LYNKUET_LAAD_PIPELINE --once
9) Optional — Run tests

python -m pytest -q


-------------------Run Streamlit app

**Version 1** (original Dashboard + Execution Monitor):

```powershell
.\run_ui.ps1
# or
.\run_ui_v1.ps1
```

URL: http://localhost:8501

**Version 2** (adds Dashboard 1 task history view + V1 screens):

```powershell
.\run_ui_v2.ps1
```

URL: http://localhost:8502

See [docs/VERSIONS.md](docs/VERSIONS.md) for details. Both versions can run simultaneously.

First-time Streamlit install:

```powershell
.\.venv\Scripts\python.exe -m pip install streamlit
```
