from datetime import datetime
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

from src.orchestrator.scheduled_dq_runner import ScheduledDQRunner


def _runner_with_mocks(job_cfg: dict) -> ScheduledDQRunner:
    runner = ScheduledDQRunner.__new__(ScheduledDQRunner)
    runner.task_policy = {"database": "CPH_DB_PROD", "schema": "MODEL_V2", "scheduled_jobs": {"LYNKUET_LAAD_DQ": job_cfg}}
    runner.job_key = "LYNKUET_LAAD_DQ"
    runner.job_cfg = job_cfg
    runner.sf_client = MagicMock()
    runner.cursor_store = MagicMock()
    runner.notification_agent = MagicMock()
    runner._schedule = job_cfg.get("schedule", {})
    return runner


def test_in_schedule_window_friday_after_5pm_ist():
    job_cfg = {
        "enabled": True,
        "task_name": "TASK_PROC_IQVIA_LAAD_EZN_WEEKLY_L1",
        "schedule": {"day_of_week": "friday", "after_time": "17:00", "timezone": "Asia/Kolkata"},
        "on_task_success": {"call_sql": "CALL test()"},
    }
    runner = _runner_with_mocks(job_cfg)
    friday_6pm = datetime(2026, 6, 5, 18, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    with patch("src.utils.schedule.datetime") as mock_dt:
        mock_dt.now.return_value = friday_6pm
        assert runner._in_schedule_window() is True


def test_outside_schedule_window_before_5pm():
    job_cfg = {
        "enabled": True,
        "task_name": "TASK_PROC_IQVIA_LAAD_EZN_WEEKLY_L1",
        "schedule": {"day_of_week": "friday", "after_time": "17:00", "timezone": "Asia/Kolkata"},
        "on_task_success": {"call_sql": "CALL test()"},
    }
    runner = _runner_with_mocks(job_cfg)
    friday_4pm = datetime(2026, 6, 5, 16, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    with patch("src.utils.schedule.datetime") as mock_dt:
        mock_dt.now.return_value = friday_4pm
        assert runner._in_schedule_window() is False


def test_run_once_executes_dqm_when_task_successful_today():
    job_cfg = {
        "enabled": True,
        "task_name": "TASK_PROC_IQVIA_LAAD_EZN_WEEKLY_L1",
        "schedule": {"day_of_week": "friday", "after_time": "17:00", "timezone": "Asia/Kolkata"},
        "on_task_success": {
            "call_sql": "CALL CPH_DB_PROD.MODEL_V2.run_dqm_validation(...)",
            "result_table": "CPH_DB_PROD.MODEL_V2.LYNKUET_LAAD_DQ_RESULT",
            "check_ids": "1,2",
        },
    }
    runner = _runner_with_mocks(job_cfg)
    runner.cursor_store.is_new_run.return_value = True
    runner.sf_client.get_task_execution_status_today.return_value = {
        "NAME": "TASK_PROC_IQVIA_LAAD_EZN_WEEKLY_L1",
        "STATE": "SUCCEEDED",
        "QUERY_ID": "q123",
        "COMPLETED_TIME": "2026-06-05 18:30:00",
        "TASK_EXECUTION_STATUS_TODAY": "Successful",
    }
    runner.sf_client.call_procedure.return_value = {
        "status": "SUCCESS",
        "columns": ["RUN_DQM_VALIDATION"],
        "rows": [("SUCCESS: Executed 2 QCs | Pass: 2 | Fail: 0 | Internal: @x | S3: s3://x",)],
    }

    friday_6pm = datetime(2026, 6, 5, 18, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    with patch("src.utils.schedule.datetime") as mock_dt:
        mock_dt.now.return_value = friday_6pm
        result = runner.run_once()

    assert result["status"] == "SUCCESS"
    assert result["dqm_evaluation"]["validation_passed"] is True
    runner.sf_client.call_procedure.assert_called_once()
    runner.cursor_store.mark_processed.assert_called_once()
    runner.notification_agent.notify_failure.assert_not_called()


def test_run_once_fails_when_pass_not_equal_executed():
    job_cfg = {
        "enabled": True,
        "task_name": "TASK_PROC_IQVIA_LAAD_EZN_WEEKLY_L1",
        "schedule": {"day_of_week": "friday", "after_time": "17:00", "timezone": "Asia/Kolkata"},
        "on_task_success": {
            "call_sql": "CALL CPH_DB_PROD.MODEL_V2.run_dqm_validation(...)",
        },
    }
    runner = _runner_with_mocks(job_cfg)
    runner.cursor_store.is_new_run.return_value = True
    runner.sf_client.get_task_execution_status_today.return_value = {
        "NAME": "TASK_PROC_IQVIA_LAAD_EZN_WEEKLY_L1",
        "STATE": "SUCCEEDED",
        "QUERY_ID": "q123",
        "COMPLETED_TIME": "2026-06-05 18:30:00",
        "TASK_EXECUTION_STATUS_TODAY": "Successful",
    }
    runner.sf_client.call_procedure.return_value = {
        "status": "SUCCESS",
        "columns": ["RUN_DQM_VALIDATION"],
        "rows": [("SUCCESS: Executed 2 QCs | Pass: 0 | Fail: 2 | Internal: @x | S3: s3://x",)],
    }

    friday_6pm = datetime(2026, 6, 5, 18, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    with patch("src.utils.schedule.datetime") as mock_dt:
        mock_dt.now.return_value = friday_6pm
        result = runner.run_once()

    assert result["status"] == "FAIL"
    assert result["dqm_evaluation"]["validation_passed"] is False
    assert result["dqm_evaluation"]["pass"] == 0
    assert result["dqm_evaluation"]["executed"] == 2
    runner.notification_agent.notify_failure.assert_called_once()
