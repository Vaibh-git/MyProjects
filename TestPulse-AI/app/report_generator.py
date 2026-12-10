"""Generate evidence-linked Markdown investigation reports."""

from __future__ import annotations

from pathlib import Path

from app.classifier import FailureCategory, classify_failure
from app.parser import TestRunReport, TestResult


_DEBUG_CHECKS = {
    FailureCategory.TIMEOUT: (
        "Check whether the page or action was still progressing when the timeout expired.",
        "Review the recorded trace or screenshot and confirm the expected wait condition matches the UI state.",
    ),
    FailureCategory.LOCATOR: (
        "Inspect the locator against the rendered page at the failure point; check for zero or multiple matches.",
        "Prefer a unique, user-facing role or label locator when the page supports one.",
    ),
    FailureCategory.ASSERTION: (
        "Compare the expected value with the actual value in the captured assertion output.",
        "Check the relevant page state and test data at the failure point before changing the assertion.",
    ),
    FailureCategory.NETWORK: (
        "Check the CI runner's DNS, connectivity, and access to the requested host.",
        "Compare the request outcome with a local run and inspect available browser network logs.",
    ),
    FailureCategory.UNKNOWN: (
        "Inspect the full stack trace and available Playwright trace, screenshot, and attachments.",
        "Compare the failing run with a recent passing run before assigning a cause.",
    ),
}


def generate_markdown(report: TestRunReport) -> str:
    """Build a Markdown summary and cautious investigation notes."""
    lines = [
        "# TestPulse Investigation Report",
        "",
        "## Execution summary",
        "",
        f"- Total: {report.summary.total}",
        f"- Passed: {report.summary.passed}",
        f"- Failed: {report.summary.failed}",
        f"- Skipped: {report.summary.skipped}",
    ]
    failures = [test for test in report.tests if test.status == "failed"]
    if not failures:
        lines.extend(["", "No failed tests were recorded."])
        return "\n".join(lines) + "\n"

    lines.extend(["", "## Failed tests"])
    for test in failures:
        classification = classify_failure(test)
        lines.extend(
            [
                "",
                f"### `{_escape_inline(test.node_id)}`",
                "",
                f"- **Category:** {classification.category.value}",
                f"- **Confidence:** {classification.confidence}",
                f"- **Failure phase:** {test.failure_phase or 'not recorded'}",
                f"- **Duration:** {test.duration_seconds:.3f}s",
                f"- **Retries:** {test.retry}",
                "",
                "**Observed error**",
                "",
                "```text",
                _safe_code_block(test.error_message or "No error message was recorded."),
                "```",
                "",
                "**Classification evidence**",
                "",
            ]
        )
        if classification.evidence:
            lines.extend(f"- `{_escape_inline(evidence)}`" for evidence in classification.evidence)
        else:
            lines.append("- No recognized signature was found in the captured error fields.")
        lines.extend(
            [
                "",
                f"**Uncertainty:** {classification.uncertainty}",
                "",
                "**Debugging checks**",
                "",
            ]
        )
        lines.extend(f"- {check}" for check in _DEBUG_CHECKS[classification.category])
        if test.stack_trace:
            lines.extend(
                [
                    "",
                    "<details>",
                    "<summary>Stack trace</summary>",
                    "",
                    "```text",
                    _safe_code_block(test.stack_trace),
                    "```",
                    "",
                    "</details>",
                ]
            )
    return "\n".join(lines) + "\n"


def write_markdown_report(report: TestRunReport, path: str | Path) -> Path:
    """Write a Markdown report, creating parent directories if needed."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(generate_markdown(report), encoding="utf-8")
    return output_path


def _safe_code_block(value: str) -> str:
    """Prevent captured errors from terminating their Markdown code fence."""
    return value.replace("```", "` ` `")


def _escape_inline(value: str) -> str:
    """Keep backticks in test names or evidence from breaking inline code."""
    return value.replace("`", "\\`")
