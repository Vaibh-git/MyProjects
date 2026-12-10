"""Read and validate TestPulse JSON execution reports."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ReportParseError(ValueError):
    """Raised when a report cannot be read or has an invalid structure."""


@dataclass(frozen=True)
class TestResult:
    """Normalized information for one executed test."""

    test_name: str
    test_file: str
    node_id: str
    status: str
    failure_phase: str | None
    error_message: str | None
    stack_trace: str | None
    duration_seconds: float
    retry: int
    attachments: tuple[Any, ...]


@dataclass(frozen=True)
class TestSummary:
    """Counts of tests in a report."""

    total: int
    passed: int
    failed: int
    skipped: int


@dataclass(frozen=True)
class TestRunReport:
    """Validated TestPulse report data."""

    tool: str
    schema_version: str
    summary: TestSummary
    tests: tuple[TestResult, ...]


def parse_report(path: str | Path) -> TestRunReport:
    """Read a TestPulse JSON report and return its validated test results.

    Raises ``ReportParseError`` for file, JSON, or structural problems rather
    than silently dropping fields or returning a partially parsed report.
    """
    report_path = Path(path)
    try:
        raw = json.loads(report_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ReportParseError(f"Could not read report {report_path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ReportParseError(f"Report is not valid JSON: {exc}") from exc

    if not isinstance(raw, dict):
        raise ReportParseError("Report root must be a JSON object.")
    summary_data = raw.get("summary")
    tests_data = raw.get("tests")
    if not isinstance(summary_data, dict):
        raise ReportParseError("Report field 'summary' must be an object.")
    if not isinstance(tests_data, list):
        raise ReportParseError("Report field 'tests' must be an array.")

    try:
        summary = TestSummary(
            total=_count(summary_data, "total"),
            passed=_count(summary_data, "passed"),
            failed=_count(summary_data, "failed"),
            skipped=_count(summary_data, "skipped"),
        )
        tests = tuple(_parse_test(test, index) for index, test in enumerate(tests_data))
    except (TypeError, ValueError) as exc:
        raise ReportParseError(str(exc)) from exc

    if summary.total != len(tests):
        raise ReportParseError(
            f"Summary total ({summary.total}) does not match test count ({len(tests)})."
        )

    return TestRunReport(
        tool=_required_string(raw, "tool", "report"),
        schema_version=_required_string(raw, "schema_version", "report"),
        summary=summary,
        tests=tests,
    )


def _count(data: dict[str, Any], field: str) -> int:
    value = data.get(field)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"Summary field '{field}' must be a non-negative integer.")
    return value


def _required_string(data: dict[str, Any], field: str, context: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{context} field '{field}' must be a non-empty string.")
    return value


def _optional_string(data: dict[str, Any], field: str, context: str) -> str | None:
    value = data.get(field)
    if value is not None and not isinstance(value, str):
        raise ValueError(f"Test {context} field '{field}' must be a string or null.")
    return value


def _parse_test(value: Any, index: int) -> TestResult:
    context = f"at index {index}"
    if not isinstance(value, dict):
        raise ValueError(f"Test {context} must be an object.")
    duration = value.get("duration_seconds", 0.0)
    retry = value.get("retry", 0)
    attachments = value.get("attachments", [])
    if isinstance(duration, bool) or not isinstance(duration, (int, float)) or duration < 0:
        raise ValueError(f"Test {context} field 'duration_seconds' must be non-negative.")
    if isinstance(retry, bool) or not isinstance(retry, int) or retry < 0:
        raise ValueError(f"Test {context} field 'retry' must be a non-negative integer.")
    if not isinstance(attachments, list):
        raise ValueError(f"Test {context} field 'attachments' must be an array.")
    status = _required_string(value, "status", context)
    if status not in {"passed", "failed", "skipped", "xfailed", "xpassed"}:
        raise ValueError(f"Test {context} has unsupported status '{status}'.")

    return TestResult(
        test_name=_required_string(value, "test_name", context),
        test_file=_required_string(value, "test_file", context),
        node_id=_required_string(value, "node_id", context),
        status=status,
        failure_phase=_optional_string(value, "failure_phase", context),
        error_message=_optional_string(value, "error_message", context),
        stack_trace=_optional_string(value, "stack_trace", context),
        duration_seconds=float(duration),
        retry=retry,
        attachments=tuple(attachments),
    )
