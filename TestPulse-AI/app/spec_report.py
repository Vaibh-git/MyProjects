"""Render requirement-derived test plans as JSON and Markdown."""

from __future__ import annotations

import json
import csv
import io
from dataclasses import asdict
from pathlib import Path

from app.spec_generator import RequirementTestPlan


def write_test_plan(
    plan: RequirementTestPlan,
    json_path: str | Path,
    markdown_path: str | Path,
    csv_path: str | Path | None = None,
) -> None:
    """Write JSON and Markdown plans, plus an optional spreadsheet-friendly CSV."""
    json_output = Path(json_path)
    markdown_output = Path(markdown_path)
    json_output.parent.mkdir(parents=True, exist_ok=True)
    markdown_output.parent.mkdir(parents=True, exist_ok=True)
    json_output.write_text(json.dumps(asdict(plan), indent=2) + "\n", encoding="utf-8")
    markdown_output.write_text(render_test_plan(plan), encoding="utf-8")
    if csv_path is not None:
        csv_output = Path(csv_path)
        csv_output.parent.mkdir(parents=True, exist_ok=True)
        csv_output.write_text(render_test_plan_csv(plan), encoding="utf-8", newline="")


def write_playwright_drafts(plan: RequirementTestPlan, path: str | Path) -> int:
    """Write available generated test functions without running them.

    Returns the number of test functions written. The file is a draft and must
    be reviewed before it is added to a real test suite.
    """
    drafts = [case.playwright_draft for case in plan.cases if case.playwright_draft]
    if not drafts:
        return 0
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        '"""AI-generated Playwright test drafts. Review before running."""\n\n'
        "from playwright.sync_api import Page, expect\n\n\n"
    )
    output_path.write_text(header + "\n\n\n".join(draft.rstrip() for draft in drafts) + "\n", encoding="utf-8")
    return len(drafts)


def render_test_plan(plan: RequirementTestPlan) -> str:
    """Format cases, open questions, and blockers in readable Markdown."""
    lines = [
        "# Requirement Test Plan",
        "",
        "> AI-generated draft. Review assumptions, expected results, and blockers with the product owner before automating or merging tests.",
        "",
        "## Requirement summary",
        "",
        plan.requirement_summary,
        "",
        "## Acceptance-criterion coverage",
        "",
        "| Criterion | Coverage | Linked cases | Source evidence |",
        "|---|---|---|---|",
    ]
    lines.extend(
        f"| {criterion.criterion_id} | {criterion.status.upper()} | "
        f"{', '.join(criterion.covered_by) or '—'} | {_table_cell(criterion.text)} |"
        for criterion in plan.acceptance_criteria
    )
    lines.extend(
        [
            "",
            "",
            f"## Test cases ({len(plan.cases)})",
        ]
    )
    for case in plan.cases:
        lines.extend(
            [
                "",
                f"### {case.case_id}: {case.title}",
                "",
                f"- **Category:** {case.category}",
                f"- **Priority:** {case.priority}",
                f"- **Acceptance criteria:** {', '.join(case.criterion_ids)}",
                "",
                "**Requirement evidence**",
                "",
            ]
        )
        lines.extend(f"> {_quote(evidence)}" for evidence in case.requirement_evidence)
        _add_list(lines, "Preconditions", case.preconditions)
        _add_numbered(lines, "Steps", case.steps)
        _add_list(lines, "Expected results", case.expected_results)
        _add_list(lines, "Assumptions to verify", case.assumptions)
        _add_list(lines, "Automation outline", case.automation_outline)
        _add_list(lines, "Automation blockers", case.automation_blockers)
        if case.playwright_draft:
            lines.extend(
                [
                    "",
                    "**Playwright code draft (review before running)**",
                    "",
                    "```python",
                    case.playwright_draft.rstrip(),
                    "```",
                ]
            )

    _add_list(lines, "Clarifying questions", plan.clarifying_questions)
    _add_list(lines, "Coverage gaps", plan.coverage_gaps)
    return "\n".join(lines).rstrip() + "\n"


def render_test_plan_csv(plan: RequirementTestPlan) -> str:
    """Render cases as CSV for spreadsheet or test-management import workflows."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "case_id",
            "title",
            "category",
            "priority",
            "criterion_ids",
            "criterion_coverage",
            "uncovered_criteria",
            "requirement_evidence",
            "preconditions",
            "steps",
            "expected_results",
            "assumptions",
            "automation_outline",
            "automation_blockers",
            "playwright_draft",
        ]
    )
    criterion_status = {criterion.criterion_id: criterion.status for criterion in plan.acceptance_criteria}
    for case in plan.cases:
        writer.writerow(
            _csv_safe(value)
            for value in [
                case.case_id,
                case.title,
                case.category,
                case.priority,
                "; ".join(case.criterion_ids),
                "; ".join(f"{item}={criterion_status[item]}" for item in case.criterion_ids),
                " | ".join(f"{item.criterion_id}: {item.text}" for item in plan.acceptance_criteria if item.status == "uncovered"),
                " | ".join(case.requirement_evidence),
                " | ".join(case.preconditions),
                " | ".join(case.steps),
                " | ".join(case.expected_results),
                " | ".join(case.assumptions),
                " | ".join(case.automation_outline),
                " | ".join(case.automation_blockers),
                case.playwright_draft,
            ]
        )
    return buffer.getvalue()


def _add_list(lines: list[str], title: str, values: tuple[str, ...]) -> None:
    lines.extend(["", f"**{title}**", ""])
    if values:
        lines.extend(f"- {value}" for value in values)
    else:
        lines.append("- None identified.")


def _add_numbered(lines: list[str], title: str, values: tuple[str, ...]) -> None:
    lines.extend(["", f"**{title}**", ""])
    if values:
        lines.extend(f"{index}. {value}" for index, value in enumerate(values, 1))
    else:
        lines.append("- No steps provided.")


def _quote(value: str) -> str:
    return value.replace("\n", " ").strip()


def _table_cell(value: str) -> str:
    return " ".join(value.split()).replace("|", "\\|")


def _csv_safe(value: str) -> str:
    """Prevent spreadsheet formula execution from generated or source text."""
    if value.lstrip().startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value
