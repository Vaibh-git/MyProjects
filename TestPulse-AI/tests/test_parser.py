import json

import pytest

from app.parser import ReportParseError, parse_report


def _report() -> dict:
    return {
        "tool": "TestPulse",
        "schema_version": "1.0",
        "summary": {"total": 1, "passed": 0, "failed": 1, "skipped": 0},
        "tests": [
            {
                "test_name": "test_example",
                "test_file": "tests/test_example.py",
                "node_id": "tests/test_example.py::test_example",
                "status": "failed",
                "failure_phase": "call",
                "error_message": "expected 1, got 2",
                "stack_trace": "Traceback details",
                "duration_seconds": 0.25,
                "retry": 0,
                "attachments": [],
            }
        ],
    }


def test_parse_report_extracts_test_and_summary(tmp_path):
    report_file = tmp_path / "results.json"
    report_file.write_text(json.dumps(_report()), encoding="utf-8")

    report = parse_report(report_file)

    assert report.summary.failed == 1
    assert report.tests[0].error_message == "expected 1, got 2"
    assert report.tests[0].stack_trace == "Traceback details"
    assert report.tests[0].duration_seconds == 0.25


def test_parse_report_rejects_malformed_json(tmp_path):
    report_file = tmp_path / "results.json"
    report_file.write_text("{broken", encoding="utf-8")

    with pytest.raises(ReportParseError, match="valid JSON"):
        parse_report(report_file)


def test_parse_report_rejects_missing_fields(tmp_path):
    report_file = tmp_path / "results.json"
    report_file.write_text(json.dumps({"summary": {}, "tests": []}), encoding="utf-8")

    with pytest.raises(ReportParseError, match="Summary field 'total'"):
        parse_report(report_file)


def test_parse_report_rejects_summary_count_mismatch(tmp_path):
    data = _report()
    data["summary"]["total"] = 2
    report_file = tmp_path / "results.json"
    report_file.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ReportParseError, match="does not match"):
        parse_report(report_file)
