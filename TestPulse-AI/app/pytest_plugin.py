"""Pytest plugin that writes a compact TestPulse JSON execution report."""

from __future__ import annotations

import json
import os
from pathlib import Path
from time import perf_counter
from typing import Any

import pytest


_START_TIME: pytest.StashKey[float] = pytest.StashKey()
_REPORTS: pytest.StashKey[list[dict[str, Any]]] = pytest.StashKey()


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register the report destination option."""
    parser.addoption(
        "--testpulse-report",
        action="store",
        default=os.environ.get("TESTPULSE_RESULTS_PATH", "artifacts/results.json"),
        help="Path for the TestPulse JSON report (default: artifacts/results.json).",
    )


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> None:
    """Start measuring a test before its setup phase begins."""
    item.stash[_START_TIME] = perf_counter()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[Any]
) -> Any:
    """Capture each pytest phase; session finish later folds phases together."""
    outcome = yield
    report = outcome.get_result()

    reports = item.stash.setdefault(_REPORTS, [])
    if report.when == "call":
        start = item.stash.get(_START_TIME, perf_counter())
        duration = max(0.0, perf_counter() - start)
        phase = "call"
    else:
        duration = 0.0
        phase = report.when

    failure_details = str(report.longrepr) if report.failed else None
    attachments = getattr(report, "extra", None)
    try:
        test_file = str(item.path.relative_to(item.config.rootpath))
    except ValueError:
        test_file = str(item.path)

    result: dict[str, Any] = {
        "test_name": item.name,
        "test_file": test_file,
        "node_id": item.nodeid,
        "status": (
            "failed"
            if report.failed
            else "xfailed"
            if getattr(report, "wasxfail", None)
            else report.outcome
        ),
        "phase": phase,
        "failure_phase": phase if report.failed else None,
        "error_message": str(call.excinfo.value) if report.failed and call.excinfo else None,
        "stack_trace": failure_details,
        "duration_seconds": round(duration, 6),
        "retry": int(getattr(item, "execution_count", 1)) - 1,
        "attachments": attachments or [],
    }
    reports.append(result)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Write one result per test after all test phases have completed."""
    report_path = Path(session.config.getoption("--testpulse-report"))
    report_path.parent.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    for item in session.items:
        phase_results = item.stash.get(_REPORTS, [])
        if not phase_results:
            continue
        selected = next(
            (result for result in phase_results if result["status"] == "failed"),
            next(
                (result for result in phase_results if result["phase"] == "call"),
                phase_results[-1],
            ),
        )
        selected.pop("phase", None)
        results.append(selected)

    summary = {
        "total": len(results),
        "passed": sum(result["status"] in {"passed", "xpassed"} for result in results),
        "failed": sum(result["status"] == "failed" for result in results),
        "skipped": sum(result["status"] in {"skipped", "xfailed"} for result in results),
    }
    payload = {
        "tool": "TestPulse",
        "schema_version": "1.0",
        "summary": summary,
        "tests": results,
    }
    report_path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
