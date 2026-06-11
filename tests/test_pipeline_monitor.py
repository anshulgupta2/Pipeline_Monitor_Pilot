from unittest.mock import MagicMock, patch

from src.orchestrator.pipeline_monitor import PipelineMonitor
from src.state.pipeline_state_store import PipelineStateStore


def _monitor_with_mocks(pipeline_cfg: dict, pipeline_tasks: dict) -> PipelineMonitor:
    monitor = PipelineMonitor.__new__(PipelineMonitor)
    monitor.task_policy = {
        "database": "CPH_DB_PROD",
        "schema": "MODEL_V2",
        "pipelines": {"TEST_PIPELINE": pipeline_cfg},
        "pipeline_tasks": pipeline_tasks,
    }
    monitor.pipeline_key_filter = "TEST_PIPELINE"
    monitor.sf_client = MagicMock()
    monitor.check_executor = MagicMock()
    monitor.state_store = PipelineStateStore()
    monitor.notification_agent = MagicMock()
    return monitor


def test_pipeline_waits_for_task1_before_advancing(tmp_path):
    pipeline_cfg = {
        "enabled": True,
        "poll_interval_sec": 300,
        "schedule": {},
        "execution_order": ["TASK_L1", "TASK_L2"],
    }
    pipeline_tasks = {
        "TASK_L1": {"task_name": "SNOW_TASK_1", "on_success": {"type": "dqm_procedure", "call_sql": "CALL t1()"}},
        "TASK_L2": {"task_name": "SNOW_TASK_2", "on_success": {"type": "dqm_procedure", "call_sql": "CALL t2()"}},
    }
    monitor = _monitor_with_mocks(pipeline_cfg, pipeline_tasks)
    monitor.state_store = PipelineStateStore(tmp_path / "pipeline_state.json")

    monitor.sf_client.get_task_execution_status_today.return_value = None
    result = monitor._process_pipeline("TEST_PIPELINE", pipeline_cfg)
    assert result["status"] == "WAITING"
    assert result["task_key"] == "TASK_L1"


def test_pipeline_advances_to_task2_after_task1_dqs_pass(tmp_path):
    pipeline_cfg = {
        "enabled": True,
        "poll_interval_sec": 300,
        "schedule": {},
        "execution_order": ["TASK_L1", "TASK_L2"],
    }
    pipeline_tasks = {
        "TASK_L1": {"task_name": "SNOW_TASK_1", "on_success": {"type": "dqm_procedure", "call_sql": "CALL t1()"}},
        "TASK_L2": {"task_name": "SNOW_TASK_2", "on_success": {"type": "dqm_procedure", "call_sql": "CALL t2()"}},
    }
    monitor = _monitor_with_mocks(pipeline_cfg, pipeline_tasks)
    monitor.state_store = PipelineStateStore(tmp_path / "pipeline_state.json")

    status_row = {
        "STATE": "SUCCEEDED",
        "QUERY_ID": "q1",
        "COMPLETED_TIME": "2026-06-05 18:00:00",
        "TASK_EXECUTION_STATUS_TODAY": "Successful",
    }
    monitor.sf_client.get_task_execution_status_today.return_value = status_row
    monitor.check_executor.run_on_success.return_value = {"validation_passed": True, "results": []}

    with patch("src.orchestrator.pipeline_monitor.PipelineMonitor._pipeline_run_id", return_value="2026-06-05"):
        result = monitor._process_pipeline("TEST_PIPELINE", pipeline_cfg)

    assert result["status"] == "STEP_PASSED"
    assert result["task_key"] == "TASK_L1"
    assert result["next_task_key"] == "TASK_L2"

    state = monitor.state_store.get("TEST_PIPELINE")
    assert state["current_step"] == 1


def test_pipeline_stops_on_dq_failure(tmp_path):
    pipeline_cfg = {
        "enabled": True,
        "poll_interval_sec": 300,
        "schedule": {},
        "execution_order": ["TASK_L1", "TASK_L2"],
    }
    pipeline_tasks = {
        "TASK_L1": {"task_name": "SNOW_TASK_1", "on_success": {"type": "dqm_procedure", "call_sql": "CALL t1()"}},
        "TASK_L2": {"task_name": "SNOW_TASK_2", "on_success": {"type": "dqm_procedure", "call_sql": "CALL t2()"}},
    }
    monitor = _monitor_with_mocks(pipeline_cfg, pipeline_tasks)
    monitor.state_store = PipelineStateStore(tmp_path / "pipeline_state.json")

    monitor.sf_client.get_task_execution_status_today.return_value = {
        "STATE": "SUCCEEDED",
        "QUERY_ID": "q1",
        "COMPLETED_TIME": "2026-06-05 18:00:00",
        "TASK_EXECUTION_STATUS_TODAY": "Successful",
    }
    monitor.check_executor.run_on_success.return_value = {
        "validation_passed": False,
        "results": [{"validation_passed": False}],
    }

    with patch("src.orchestrator.pipeline_monitor.PipelineMonitor._pipeline_run_id", return_value="2026-06-05"):
        result = monitor._process_pipeline("TEST_PIPELINE", pipeline_cfg)

    assert result["status"] == "FAIL"
    state = monitor.state_store.get("TEST_PIPELINE")
    assert state["status"] == "FAILED"
    monitor.notification_agent.notify_failure.assert_called_once()
