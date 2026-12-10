from app.classifier import FailureCategory
from app.parser import (
    TestResult as ResultRecord,
    TestRunReport as ParsedRun,
    TestSummary as RunSummary,
)
from app.report_generator import generate_markdown


def _run_report(test: ResultRecord) -> ParsedRun:
    return ParsedRun(
        tool="TestPulse",
        schema_version="1.0",
        summary=RunSummary(total=1, passed=0, failed=1, skipped=0),
        tests=(test,),
    )


def test_markdown_report_shows_category_evidence_and_uncertainty():
    test = ResultRecord(
        test_name="test_timeout",
        test_file="tests/test_example.py",
        node_id="tests/test_example.py::test_timeout",
        status="failed",
        failure_phase="call",
        error_message="playwright._impl._errors.TimeoutError: waiting for page",
        stack_trace="TimeoutError: waiting for page",
        duration_seconds=3.0,
        retry=0,
        attachments=(),
    )

    markdown = generate_markdown(_run_report(test))

    assert FailureCategory.TIMEOUT.value in markdown
    assert "Classification evidence" in markdown
    assert "does not confirm the underlying root cause" in markdown
    assert "Debugging checks" in markdown


def test_markdown_report_handles_no_failures():
    passed_test = ResultRecord(
        test_name="test_ok",
        test_file="tests/test_example.py",
        node_id="tests/test_example.py::test_ok",
        status="passed",
        failure_phase=None,
        error_message=None,
        stack_trace=None,
        duration_seconds=0.5,
        retry=0,
        attachments=(),
    )
    report = ParsedRun(
        tool="TestPulse",
        schema_version="1.0",
        summary=RunSummary(total=1, passed=1, failed=0, skipped=0),
        tests=(passed_test,),
    )

    assert "No failed tests were recorded." in generate_markdown(report)
