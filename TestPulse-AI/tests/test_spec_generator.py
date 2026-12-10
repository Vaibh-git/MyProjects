import json
from types import SimpleNamespace

import pytest

from app.spec_generator import SpecGenerationError, generate_test_plan
from app.spec_report import render_test_plan, render_test_plan_csv, write_test_plan


REQUIREMENT = "Valid email and password open the account dashboard."


def _raw_plan(evidence=REQUIREMENT):
    return {
        "requirement_summary": "Registered users sign in to reach the dashboard.",
        "acceptance_criteria": [
            {"criterion_id": "AC-001", "evidence": REQUIREMENT},
        ],
        "cases": [
            {
                "case_id": "AUTH-001",
                "title": "Valid credentials open the dashboard",
                "category": "functional",
                "priority": "P1",
                "criterion_ids": ["AC-001"],
                "requirement_evidence": [evidence],
                "preconditions": ["A registered account is available."],
                "steps": ["Enter valid credentials.", "Select Sign in."],
                "expected_results": ["The account dashboard is displayed."],
                "assumptions": [],
                "automation_outline": ["Use the project's existing account fixture."],
                "automation_blockers": ["The sign-in selectors are not confirmed."],
                "playwright_draft": "",
            }
        ],
        "clarifying_questions": ["How is the test account provisioned?"],
        "coverage_gaps": [],
    }


class FakeResponses:
    def __init__(self, result):
        self.result = result
        self.request = None

    def create(self, **kwargs):
        self.request = kwargs
        return SimpleNamespace(output_text=json.dumps(self.result))


class FakeClient:
    def __init__(self, result):
        self.responses = FakeResponses(result)


def test_generate_plan_uses_schema_and_keeps_requirement_evidence():
    client = FakeClient(_raw_plan())

    plan = generate_test_plan(REQUIREMENT, context="App uses Playwright", client=client)

    assert plan.cases[0].requirement_evidence == (REQUIREMENT,)
    assert plan.clarifying_questions == ("How is the test account provisioned?",)
    assert client.responses.request["text"]["format"]["type"] == "json_schema"
    assert "App uses Playwright" in client.responses.request["input"]
    assert client.responses.request["store"] is False


def test_plan_rejects_evidence_not_present_in_requirement():
    client = FakeClient(_raw_plan("The app supports biometric sign-in."))

    with pytest.raises(SpecGenerationError, match="not present verbatim"):
        generate_test_plan(REQUIREMENT, client=client)


def test_plan_rejects_empty_requirement_before_calling_llm():
    with pytest.raises(SpecGenerationError, match="empty"):
        generate_test_plan("  ", client=FakeClient(_raw_plan()))


def test_plan_rejects_invalid_response_shape():
    client = FakeClient(
        {
            "requirement_summary": "No cases",
            "acceptance_criteria": [{"criterion_id": "AC-001", "evidence": REQUIREMENT}],
            "cases": [],
        }
    )

    with pytest.raises(SpecGenerationError, match="at least one"):
        generate_test_plan(REQUIREMENT, client=client)


def test_plan_computes_criterion_coverage_and_reports_uncovered_criteria():
    raw = _raw_plan()
    raw["acceptance_criteria"].append(
        {"criterion_id": "AC-002", "evidence": "Valid email and password open the account dashboard."}
    )
    plan = generate_test_plan(REQUIREMENT, client=FakeClient(raw))

    assert [(criterion.criterion_id, criterion.status) for criterion in plan.acceptance_criteria] == [
        ("AC-001", "covered"),
        ("AC-002", "uncovered"),
    ]
    assert plan.acceptance_criteria[0].covered_by == ("AUTH-001",)
    assert any("AC-002 has no linked test case" in gap for gap in plan.coverage_gaps)


def test_plan_rejects_case_links_to_unknown_criterion():
    raw = _raw_plan()
    raw["cases"][0]["criterion_ids"] = ["AC-999"]

    with pytest.raises(SpecGenerationError, match="unknown acceptance criteria"):
        generate_test_plan(REQUIREMENT, client=FakeClient(raw))


def test_plan_rejects_code_with_file_access():
    raw = _raw_plan()
    raw["cases"][0]["playwright_draft"] = (
        "def test_AUTH_001(page):\n    open('/etc/passwd').read()\n"
    )
    client = FakeClient(raw)

    with pytest.raises(SpecGenerationError, match="disallowed name 'open'"):
        generate_test_plan(REQUIREMENT, client=client)


def test_playwright_draft_is_written_only_when_present(tmp_path):
    raw = _raw_plan()
    raw["cases"][0]["playwright_draft"] = (
        "def test_AUTH_001(page: Page) -> None:\n"
        "    page.goto('https://example.test')\n"
        "    expect(page).to_have_title('Example')\n"
    )
    plan = generate_test_plan(REQUIREMENT, client=FakeClient(raw))
    output_path = tmp_path / "test_generated.py"

    from app.spec_report import write_playwright_drafts

    assert write_playwright_drafts(plan, output_path) == 1
    assert "def test_AUTH_001" in output_path.read_text(encoding="utf-8")


def test_markdown_and_json_outputs_include_review_notes(tmp_path):
    plan = generate_test_plan(REQUIREMENT, client=FakeClient(_raw_plan()))
    json_path = tmp_path / "plans" / "test-plan.json"
    markdown_path = tmp_path / "plans" / "test-plan.md"

    write_test_plan(plan, json_path, markdown_path)

    saved = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = markdown_path.read_text(encoding="utf-8")
    assert saved["cases"][0]["case_id"] == "AUTH-001"
    assert "AI-generated draft" in markdown
    assert "Automation blockers" in markdown
    assert "Clarifying questions" in markdown
    assert render_test_plan(plan) == markdown


def test_csv_export_contains_coverage_links_and_guards_spreadsheet_formulas():
    raw = _raw_plan()
    raw["cases"][0]["title"] = "=HYPERLINK(\"https://bad.example\")"
    plan = generate_test_plan(REQUIREMENT, client=FakeClient(raw))

    csv_text = render_test_plan_csv(plan)

    assert "criterion_coverage" in csv_text
    assert "AC-001=covered" in csv_text
    assert "'=HYPERLINK" in csv_text


def test_write_test_plan_writes_csv(tmp_path):
    plan = generate_test_plan(REQUIREMENT, client=FakeClient(_raw_plan()))
    csv_path = tmp_path / "exports" / "cases.csv"

    write_test_plan(plan, tmp_path / "plan.json", tmp_path / "plan.md", csv_path)

    assert "AUTH-001" in csv_path.read_text(encoding="utf-8")
