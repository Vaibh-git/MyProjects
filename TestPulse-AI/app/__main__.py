"""Command-line entry point for TestPulse report generation."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from app.parser import ReportParseError, parse_report
from app.report_generator import write_markdown_report
from app.spec_generator import SpecGenerationError, generate_test_plan
from app.spec_report import write_playwright_drafts, write_test_plan


def main(argv: list[str] | None = None) -> int:
    """Run a target pytest project or generate a report from existing JSON."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] == "run":
        return _run_tests(arguments[1:])
    if arguments and arguments[0] == "spec":
        return _generate_spec(arguments[1:])
    if arguments and arguments[0] == "dashboard":
        return _serve_dashboard(arguments[1:])

    parser = argparse.ArgumentParser(
        prog="python -m app",
        description="Generate an investigation report from TestPulse pytest results.",
    )
    parser.add_argument("report", nargs="?", default="artifacts/results.json")
    parser.add_argument(
        "--output",
        "-o",
        default="reports/investigation.md",
        help="Markdown output path (default: reports/investigation.md).",
    )
    args = parser.parse_args(arguments)

    try:
        run_report = parse_report(args.report)
        output_path = write_markdown_report(run_report, args.output)
    except (ReportParseError, OSError) as exc:
        print(f"TestPulse: {exc}", file=sys.stderr)
        return 1

    print(f"Investigation report written to {output_path}")
    return 0


def _run_tests(arguments: list[str]) -> int:
    """Run pytest in another project, then produce its report even on failure."""
    parser = argparse.ArgumentParser(
        prog="python -m app run",
        description="Run an existing pytest suite and create a TestPulse investigation report.",
    )
    parser.add_argument("--project", default=".", help="Project directory containing pytest tests.")
    parser.add_argument(
        "--python",
        dest="python_executable",
        default=sys.executable,
        help="Python executable with the target project's test dependencies.",
    )
    parser.add_argument("--report", help="JSON report path, relative to the project by default.")
    parser.add_argument("--output", help="Markdown path, relative to the project by default.")
    parser.add_argument(
        "pytest_args",
        nargs=argparse.REMAINDER,
        help="Arguments passed to pytest after -- (default: -q).",
    )
    args = parser.parse_args(arguments)

    project = Path(args.project).expanduser().resolve()
    if not project.is_dir():
        print(f"TestPulse: project directory does not exist: {project}", file=sys.stderr)
        return 2

    report_path = _resolve_project_path(args.report, project, "artifacts/results.json")
    output_path = _resolve_project_path(args.output, project, "reports/investigation.md")
    pytest_args = args.pytest_args or ["-q"]
    if pytest_args and pytest_args[0] == "--":
        pytest_args = pytest_args[1:]
    if not pytest_args:
        pytest_args = ["-q"]

    plugin_root = str(Path(__file__).resolve().parent.parent)
    environment = os.environ.copy()
    current_pythonpath = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = os.pathsep.join(
        part for part in (plugin_root, current_pythonpath) if part
    )
    command = [
        args.python_executable,
        "-m",
        "pytest",
        "-p",
        "app.pytest_plugin",
        "--testpulse-report",
        str(report_path),
        *pytest_args,
    ]

    print(f"Running pytest in {project}")
    try:
        test_run = subprocess.run(command, cwd=project, env=environment, check=False)
    except OSError as exc:
        print(f"TestPulse: could not start pytest: {exc}", file=sys.stderr)
        return 2

    try:
        run_report = parse_report(report_path)
        write_markdown_report(run_report, output_path)
    except (ReportParseError, OSError) as exc:
        print(f"TestPulse: tests finished, but report generation failed: {exc}", file=sys.stderr)
        return test_run.returncode or 1

    print(f"Investigation report written to {output_path}")
    return test_run.returncode


def _generate_spec(arguments: list[str]) -> int:
    """Create a requirement-based test plan using the explicitly opted-in LLM."""
    parser = argparse.ArgumentParser(
        prog="python -m app spec",
        description="Draft test cases from a product requirement using an LLM.",
    )
    parser.add_argument("requirement", help="Path to a Markdown or text requirement file.")
    parser.add_argument(
        "--context",
        help="Optional file describing the app, user roles, test fixtures, and known UI behavior.",
    )
    parser.add_argument(
        "--llm",
        action="store_true",
        required=True,
        help="Explicitly allow sending requirement and context text to the OpenAI API.",
    )
    parser.add_argument("--model", help="Model name; defaults to TESTPULSE_SPEC_MODEL or gpt-5.4-mini.")
    parser.add_argument("--json-output", default="reports/test-plan.json")
    parser.add_argument("--markdown-output", default="reports/test-plan.md")
    parser.add_argument("--csv-output", default="reports/test-cases.csv")
    parser.add_argument("--tests-output", help="Optional path for reviewed-later Playwright test drafts.")
    parser.add_argument(
        "--overwrite-tests",
        action="store_true",
        help="Allow replacing an existing tests output file.",
    )
    args = parser.parse_args(arguments)

    try:
        if args.tests_output:
            tests_output = Path(args.tests_output)
            if tests_output.exists() and not args.overwrite_tests:
                raise OSError(
                    f"Test output already exists: {tests_output}. Choose another path or pass --overwrite-tests."
                )
        requirement = Path(args.requirement).read_text(encoding="utf-8")
        context = Path(args.context).read_text(encoding="utf-8") if args.context else ""
        plan = generate_test_plan(requirement, context=context, model=args.model)
        write_test_plan(plan, args.json_output, args.markdown_output, args.csv_output)
        draft_count = 0
        if args.tests_output:
            draft_count = write_playwright_drafts(plan, tests_output)
    except (OSError, SpecGenerationError) as exc:
        print(f"TestPulse: {exc}", file=sys.stderr)
        return 1

    print(f"Generated {len(plan.cases)} draft test cases.")
    print(f"Review: {args.markdown_output}")
    print(f"Case export: {args.csv_output}")
    if args.tests_output:
        if draft_count:
            print(f"Wrote {draft_count} unexecuted Playwright test drafts to {args.tests_output}")
        else:
            print("No Playwright code drafts were generated; review automation blockers in the plan.")
    return 0


def _resolve_project_path(value: str | None, project: Path, default: str) -> Path:
    """Resolve report output paths relative to the target project."""
    path = Path(value or default).expanduser()
    return path.resolve() if path.is_absolute() else (project / path).resolve()


def _serve_dashboard(arguments: list[str]) -> int:
    """Start the local demo dashboard on loopback."""
    parser = argparse.ArgumentParser(prog="python -m app dashboard")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1", help="Bind address; external binding requires --public-demo.")
    parser.add_argument(
        "--public-demo",
        action="store_true",
        help="Serve sanitized sample data only and disable test execution and LLM generation.",
    )
    args = parser.parse_args(arguments)
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if args.host not in {"127.0.0.1", "localhost", "::1", "0.0.0.0", "::"}:
        parser.error("--host must be a loopback address or 0.0.0.0/::")
    if args.host in {"0.0.0.0", "::"} and not args.public_demo:
        parser.error("external binding requires --public-demo, which disables execution and AI generation")
    from app.dashboard_server import run_dashboard

    run_dashboard(port=args.port, host=args.host, public_demo=args.public_demo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
