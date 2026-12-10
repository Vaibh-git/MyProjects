"""Evidence-based, deterministic failure classification."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from app.parser import TestResult


class FailureCategory(StrEnum):
    """Supported broad failure categories."""

    TIMEOUT = "TIMEOUT"
    LOCATOR = "LOCATOR"
    ASSERTION = "ASSERTION"
    NETWORK = "NETWORK"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class FailureClassification:
    """A classification with the matching evidence and its strength."""

    category: FailureCategory
    confidence: str
    evidence: tuple[str, ...]
    uncertainty: str


_RULES: tuple[tuple[FailureCategory, re.Pattern[str], str], ...] = (
    (
        FailureCategory.TIMEOUT,
        re.compile(r"\b(?:TimeoutError|TimeoutException)\b", re.IGNORECASE),
        "structured timeout exception",
    ),
    (
        FailureCategory.NETWORK,
        re.compile(
            r"\b(?:ERR_(?:NAME_NOT_RESOLVED|CONNECTION_[A-Z_]+|INTERNET_DISCONNECTED|ADDRESS_UNREACHABLE)|"
            r"ECONN(?:REFUSED|RESET|TIMEDOUT)|ENOTFOUND|EAI_AGAIN|ConnectionError|"
            r"ConnectError|DNSLookupError|NameResolutionError|socket\.gaierror)\b",
            re.IGNORECASE,
        ),
        "structured network or connection error",
    ),
    (
        FailureCategory.LOCATOR,
        re.compile(
            r"(?:strict mode violation|resolved to \d+ elements?|locator\.(?:click|fill|check|hover|wait_for)|"
            r"get_by_(?:role|text|label|test_id)|locator resolved to)",
            re.IGNORECASE,
        ),
        "Playwright locator operation or resolution evidence",
    ),
    (
        FailureCategory.ASSERTION,
        re.compile(
            r"(?:\bAssertionError\b|\bassert(?:ion)?\s*(?:\(|[:=])|"
            r"expected .{0,100}(?:to be|to equal|got|but)|Expect\.(?:to|not_to)_)",
            re.IGNORECASE,
        ),
        "assertion failure evidence",
    ),
)


def classify_failure(test: TestResult) -> FailureClassification:
    """Classify a failed test using recognizable error and stack evidence.

    The result describes an error pattern, not a confirmed underlying cause.
    Non-failed tests and failures without a recognized signature are UNKNOWN.
    """
    if test.status != "failed":
        return FailureClassification(
            FailureCategory.UNKNOWN,
            "low",
            (),
            "This test did not fail, so no failure category was inferred.",
        )

    sources = (
        ("error_message", test.error_message or ""),
        ("stack_trace", test.stack_trace or ""),
    )
    for category, pattern, reason in _RULES:
        matches = [
            f"{field}: {_matching_line(text, pattern)}"
            for field, text in sources
            if pattern.search(text)
        ]
        if matches:
            structured = "structured" in reason or category == FailureCategory.ASSERTION
            confidence = "high" if structured else "medium"
            return FailureClassification(
                category=category,
                confidence=confidence,
                evidence=tuple(matches),
                uncertainty=(
                    "The category matches the captured error pattern; it does not confirm the underlying root cause."
                ),
            )

    return FailureClassification(
        FailureCategory.UNKNOWN,
        "low",
        (),
        "The captured error does not contain enough recognized evidence to assign a category.",
    )


def _matching_line(text: str, pattern: re.Pattern[str]) -> str:
    """Return a concise, one-line excerpt containing the pattern match."""
    for line in text.splitlines():
        if pattern.search(line):
            excerpt = " ".join(line.strip().split())
            if len(excerpt) > 240:
                return f"{excerpt[:237]}..."
            return excerpt
    return ""
