import pytest

from app.classifier import FailureCategory, classify_failure
from app.parser import TestResult as ResultRecord


def _test_result(error: str = "", stack: str = "", status: str = "failed") -> ResultRecord:
    return ResultRecord(
        test_name="test_example",
        test_file="tests/test_example.py",
        node_id="tests/test_example.py::test_example",
        status=status,
        failure_phase="call" if status == "failed" else None,
        error_message=error or None,
        stack_trace=stack or None,
        duration_seconds=0.1,
        retry=0,
        attachments=(),
    )


@pytest.mark.parametrize(
    ("message", "category"),
    [
        ("playwright._impl._errors.TimeoutError: locator click timed out", FailureCategory.TIMEOUT),
        ("Error: strict mode violation: locator resolved to 2 elements", FailureCategory.LOCATOR),
        ("AssertionError: expected 6, got 5", FailureCategory.ASSERTION),
        ("net::ERR_NAME_NOT_RESOLVED", FailureCategory.NETWORK),
    ],
)
def test_classify_known_failure_patterns(message, category):
    classification = classify_failure(_test_result(error=message))

    assert classification.category == category
    assert classification.evidence
    assert classification.uncertainty


def test_unknown_when_error_has_no_recognized_evidence():
    classification = classify_failure(_test_result(error="Something unexpected happened"))

    assert classification.category == FailureCategory.UNKNOWN
    assert classification.confidence == "low"
    assert classification.evidence == ()


@pytest.mark.parametrize("message", ["", None])
def test_empty_error_is_unknown(message):
    classification = classify_failure(_test_result(error=message or ""))

    assert classification.category == FailureCategory.UNKNOWN


def test_classification_can_use_stack_trace_when_error_message_is_empty():
    classification = classify_failure(
        _test_result(stack="playwright._impl._errors.TimeoutError: timed out")
    )

    assert classification.category == FailureCategory.TIMEOUT
    assert classification.evidence[0].startswith("stack_trace:")


def test_non_failed_test_is_not_classified_as_a_failure():
    classification = classify_failure(_test_result(status="passed"))

    assert classification.category == FailureCategory.UNKNOWN
    assert "did not fail" in classification.uncertainty
