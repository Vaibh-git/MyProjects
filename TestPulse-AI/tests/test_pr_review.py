import json
from types import SimpleNamespace

import pytest

from app.pr_review import (
    PullRequestReviewError,
    fetch_public_pull_request_patch,
    review_pull_request_patch,
)

PATCH = "diff --git a/app/auth.py b/app/auth.py\nindex 0123456..abcdef0 100644\n--- a/app/auth.py\n+++ b/app/auth.py\n@@ -1 +1 @@\n-raise ValueError()\n+raise PermissionError()\n"
PLAN = {
    "acceptance_criteria": [{"criterion_id": "AC-001", "text": "Admins can sign in."}],
    "cases": [{"case_id": "AUTH-001", "title": "Admin login", "criterion_ids": ["AC-001"]}],
}
REVIEW = {
    "summary": "Authentication behavior changed; verify the admin flow.",
    "risk_level": "medium",
    "changed_files": [{
        "path": "app/auth.py",
        "change_summary": "The authorization error path changed.",
        "criterion_ids": ["AC-001"],
        "case_ids": ["AUTH-001"],
        "suggested_tests": ["Verify authorized and unauthorized sign-in outcomes."],
    }],
    "unmapped_criteria": [],
}


class FakeResponses:
    def __init__(self, result):
        self.result = result

    def create(self, **kwargs):
        self.request = kwargs
        return SimpleNamespace(output_text=json.dumps(self.result))


class FakeClient:
    def __init__(self, result):
        self.responses = FakeResponses(result)


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return PATCH.encode()


class FakeOpener:
    def open(self, request, timeout):
        assert request.full_url == "https://github.com/acme/shop/pull/12.patch"
        assert timeout == 10
        return FakeResponse()


def test_fetch_accepts_public_github_pr_and_extracts_files():
    patch, label = fetch_public_pull_request_patch("https://github.com/acme/shop/pull/12", opener=FakeOpener())
    assert label == "acme/shop#12"
    assert "app/auth.py" in patch


@pytest.mark.parametrize("url", [
    "http://github.com/acme/shop/pull/12",
    "https://evil.example/acme/shop/pull/12",
    "https://github.com.acme.example/acme/shop/pull/12",
    "https://user@github.com/acme/shop/pull/12",
    "https://github.com/acme/shop/pull/12?token=secret",
    "https://github.com/acme/shop/issues/12",
])
def test_fetch_rejects_non_public_or_non_pr_urls(url):
    with pytest.raises(PullRequestReviewError):
        fetch_public_pull_request_patch(url, opener=FakeOpener())


def test_review_maps_only_existing_criteria_and_cases():
    client = FakeClient(REVIEW)
    result = review_pull_request_patch(PATCH, PLAN, client=client)
    assert result["changed_files"][0]["case_ids"] == ["AUTH-001"]
    assert client.responses.request["store"] is False
    assert "Do not claim tests ran" in client.responses.request["instructions"]


def test_review_rejects_model_links_to_unknown_criteria():
    review = {**REVIEW, "changed_files": [{**REVIEW["changed_files"][0], "criterion_ids": ["AC-999"]}]}
    with pytest.raises(PullRequestReviewError, match="unknown acceptance criterion"):
        review_pull_request_patch(PATCH, PLAN, client=FakeClient(review))


def test_review_requires_patch_file_paths():
    with pytest.raises(PullRequestReviewError, match="No changed file paths"):
        review_pull_request_patch("plain text", PLAN, client=FakeClient(REVIEW))
