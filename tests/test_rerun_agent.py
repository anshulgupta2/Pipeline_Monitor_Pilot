from src.agents.rerun_agent import RerunAgent


def test_rerun_agent_retries_failed_checks():
    attempts = {"n": 0}

    def run_fn(checks):
        attempts["n"] += 1
        if attempts["n"] == 1:
            return [{"status": "FAIL", "check_id": checks[0]["id"]}]
        return [{"status": "PASS", "check_id": checks[0]["id"]}]

    agent = RerunAgent()
    out = agent.rerun_failed_checks(run_fn, [{"id": "X"}], max_attempts=2)
    assert attempts["n"] == 2
    assert out[0]["status"] == "PASS"
