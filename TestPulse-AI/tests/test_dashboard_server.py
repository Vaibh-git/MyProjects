from app.dashboard_server import _dashboard_state, _static_file


def test_public_dashboard_uses_static_sample_data_only():
    state = _dashboard_state(public_demo=True)

    assert state["read_only"] is True
    assert state["llm_ready"] is False
    assert state["latest_run"]["summary"]["passed"] == 3
    assert state["failure_run"]["tests"][0]["category"] == "ASSERTION"
    assert len(state["sample_plan"]["cases"]) == 6


def test_static_router_does_not_expose_arbitrary_files():
    assert _static_file("/assets/dashboard.css").is_file()
    assert _static_file("/demo/").name == "index.html"
    assert _static_file("/assets/../../.aws/credentials") is None
