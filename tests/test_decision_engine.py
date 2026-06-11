from src.orchestrator.decision_engine import DecisionEngine


def test_decision_engine_pass():
    out = DecisionEngine.summarize(
        [
            {"check_id": "A", "status": "PASS", "critical": True},
            {"check_id": "B", "status": "PASS", "critical": True},
        ]
    )
    assert out["status"] == "PASS"
    assert len(out["failed"]) == 0


def test_decision_engine_fail_on_critical():
    out = DecisionEngine.summarize(
        [
            {"check_id": "A", "status": "PASS", "critical": True},
            {"check_id": "B", "status": "FAIL", "critical": True},
        ]
    )
    assert out["status"] == "FAIL"
    assert len(out["failed"]) == 1
