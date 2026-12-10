import json
import subprocess
import sys


def _run_testpulse(project, *pytest_args):
    command = [
        sys.executable,
        "-m",
        "app",
        "run",
        "--project",
        str(project),
        "--python",
        sys.executable,
        "--",
        *pytest_args,
    ]
    return subprocess.run(command, capture_output=True, text=True, check=False)


def test_run_command_generates_reports_for_a_separate_project(tmp_path):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_sample.py").write_text(
        "def test_customer_app_check():\n    assert 2 + 2 == 4\n",
        encoding="utf-8",
    )

    result = _run_testpulse(tmp_path, "-q", "tests/")

    assert result.returncode == 0, result.stdout + result.stderr
    test_report = json.loads((tmp_path / "artifacts/results.json").read_text())
    assert test_report["summary"] == {"total": 1, "passed": 1, "failed": 0, "skipped": 0}
    assert (tmp_path / "reports/investigation.md").exists()


def test_run_command_still_generates_report_when_tests_fail(tmp_path):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_sample.py").write_text(
        "def test_customer_app_check():\n    assert 2 == 3\n",
        encoding="utf-8",
    )

    result = _run_testpulse(tmp_path, "-q", "tests/")

    assert result.returncode == 1
    test_report = json.loads((tmp_path / "artifacts/results.json").read_text())
    assert test_report["summary"]["failed"] == 1
    markdown = (tmp_path / "reports/investigation.md").read_text()
    assert "Category" in markdown
    assert "ASSERTION" in markdown
