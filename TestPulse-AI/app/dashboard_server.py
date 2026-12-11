"""Local demo dashboard server and tightly-scoped demo actions."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import threading
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from app.classifier import classify_failure
from app.parser import ReportParseError, TestRunReport, parse_report
from app.pr_review import PullRequestReviewError, fetch_public_pull_request_patch, review_pull_request_patch
from app.jenkins import JenkinsClient, JenkinsIntegrationError
from app.report_generator import generate_markdown
from app.spec_generator import SpecGenerationError, generate_test_plan
from app.spec_report import render_test_plan, render_test_plan_csv, write_test_plan


PROJECT_ROOT = Path(__file__).resolve().parent.parent
_RUN_LOCK = threading.Lock()
_PASS_REPORT = "artifacts/results.json"
_FAILURE_REPORT = "artifacts/demo-failure-results.json"
_PUBLIC_SAMPLE_DIR = PROJECT_ROOT / "dashboard" / "data"


class DashboardHandler(BaseHTTPRequestHandler):
    """Serve the dashboard and a few fixed local demo actions."""

    server_version = "TestPulseDemo/1.0"

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        route = urlparse(self.path)
        if route.path == "/api/state":
            self._send_json(200, _dashboard_state(getattr(self.server, "public_demo", False)))
            return
        if route.path == "/api/jenkins-status":
            self._jenkins_status()
            return
        if route.path == "/api/report":
            params = parse_qs(route.query)
            kind = params.get("kind", ["latest"])[0]
            if getattr(self.server, "public_demo", False):
                sample_path = _PUBLIC_SAMPLE_DIR / (
                    "demo-failure-results.json" if kind == "failure" else "demo-pass-results.json"
                )
                try:
                    markdown = generate_markdown(parse_report(sample_path))
                except (OSError, ReportParseError) as exc:
                    self._send_json(500, {"error": f"Could not load sample report: {exc}"})
                    return
                self._send_bytes(200, markdown.encode("utf-8"), "text/markdown; charset=utf-8")
                return
            report_path = PROJECT_ROOT / (
                "reports/demo-failure-investigation.md" if kind == "failure" else "reports/investigation.md"
            )
            if not report_path.is_file():
                self._send_json(404, {"error": "No report has been generated yet."})
                return
            self._send_bytes(200, report_path.read_bytes(), "text/markdown; charset=utf-8")
            return
        if route.path == "/workflow":
            workflow = (
                _PUBLIC_SAMPLE_DIR / "demo_workflow.md"
                if getattr(self.server, "public_demo", False)
                else PROJECT_ROOT / "examples/demo_workflow.md"
            )
            self._send_bytes(200, workflow.read_bytes(), "text/markdown; charset=utf-8")
            return
        static_path = _static_file(route.path, getattr(self.server, "public_demo", False))
        if static_path is None or not static_path.is_file():
            self._send_json(404, {"error": "Not found"})
            return
        content_type = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".svg": "image/svg+xml",
        }.get(static_path.suffix, "application/octet-stream")
        self._send_bytes(200, static_path.read_bytes(), content_type)

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler API
        route = urlparse(self.path).path
        try:
            payload = self._read_json()
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": str(exc)})
            return

        if getattr(self.server, "public_demo", False):
            self._send_json(403, {"error": "This hosted preview uses read-only sample data."})
            return

        if route == "/api/run-demo":
            self._run_demo(payload)
        elif route == "/api/generate-plan":
            self._generate_plan(payload)
        elif route == "/api/review-pr":
            self._review_pull_request(payload)
        elif route == "/api/jenkins-run":
            self._run_jenkins_job()
        else:
            self._send_json(404, {"error": "Not found"})

    def _run_demo(self, payload: dict) -> None:
        scenario = payload.get("scenario")
        if scenario not in {"pass", "failure"}:
            self._send_json(400, {"error": "Choose the passing or seeded-failure demo."})
            return
        if not _RUN_LOCK.acquire(blocking=False):
            self._send_json(409, {"error": "A demo test run is already in progress."})
            return
        try:
            if scenario == "pass":
                node = "tests/test_saas_onboarding.py"
                report_rel = _PASS_REPORT
                markdown_rel = "reports/investigation.md"
            else:
                node = "examples/demo_failures/test_seeded_failure.py"
                report_rel = _FAILURE_REPORT
                markdown_rel = "reports/demo-failure-investigation.md"
            command = [
                sys.executable,
                "-m",
                "app",
                "run",
                "--project",
                str(PROJECT_ROOT),
                "--python",
                sys.executable,
                "--report",
                report_rel,
                "--output",
                markdown_rel,
                "--",
                "-q",
                node,
            ]
            try:
                completed = subprocess.run(
                    command,
                    cwd=PROJECT_ROOT,
                    capture_output=True,
                    text=True,
                    timeout=180,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                self._send_json(504, {"error": "The demo run exceeded three minutes."})
                return
            report = parse_report(PROJECT_ROOT / report_rel)
            self._send_json(
                200,
                {
                    "scenario": scenario,
                    "exit_code": completed.returncode,
                    "expected_failure": scenario == "failure",
                    "summary": asdict(report.summary),
                    "tests": [_test_row(test, report) for test in report.tests],
                    "console": (completed.stdout + completed.stderr)[-6000:],
                    "report_url": f"/api/report?kind={'failure' if scenario == 'failure' else 'latest'}",
                },
            )
        except (OSError, ReportParseError) as exc:
            self._send_json(500, {"error": f"Could not complete demo run: {exc}"})
        finally:
            _RUN_LOCK.release()

    def _generate_plan(self, payload: dict) -> None:
        if payload.get("consent") is not True:
            self._send_json(400, {"error": "Confirm that this requirement may be sent to OpenAI."})
            return
        requirement = payload.get("requirement")
        context = payload.get("context", "")
        if not isinstance(requirement, str) or not isinstance(context, str):
            self._send_json(400, {"error": "Requirement and context must be text."})
            return
        try:
            plan = generate_test_plan(requirement, context=context)
            json_path = PROJECT_ROOT / "reports/dashboard-test-plan.json"
            markdown_path = PROJECT_ROOT / "reports/dashboard-test-plan.md"
            csv_path = PROJECT_ROOT / "reports/dashboard-test-cases.csv"
            write_test_plan(plan, json_path, markdown_path, csv_path)
            self._send_json(
                200,
                {
                    "plan": asdict(plan),
                    "markdown": render_test_plan(plan),
                    "csv": render_test_plan_csv(plan),
                    "case_count": len(plan.cases),
                },
            )
        except SpecGenerationError as exc:
            self._send_json(502, {"error": str(exc)})
        except OSError as exc:
            self._send_json(500, {"error": f"Could not save test plan: {exc}"})

    def _jenkins_status(self) -> None:
        if getattr(self.server, "public_demo", False):
            self._send_json(200, {"configured": False, "read_only": True})
            return
        try:
            client = JenkinsClient.from_env()
            if client is None:
                self._send_json(200, {"configured": False})
                return
            self._send_json(200, client.status())
        except JenkinsIntegrationError as exc:
            self._send_json(503, {"configured": True, "error": str(exc)})

    def _run_jenkins_job(self) -> None:
        try:
            client = JenkinsClient.from_env()
            if client is None:
                self._send_json(503, {"error": "Jenkins is not configured. Set the TESTPULSE_JENKINS_* environment variables and restart the dashboard."})
                return
            self._send_json(202, client.trigger())
        except JenkinsIntegrationError as exc:
            self._send_json(502, {"error": str(exc)})

    def _review_pull_request(self, payload: dict) -> None:
        if payload.get("consent") is not True:
            self._send_json(400, {"error": "Confirm that the public GitHub patch and test plan may be sent to OpenAI."})
            return
        pr_url = payload.get("url")
        plan = payload.get("plan")
        if not isinstance(pr_url, str) or not isinstance(plan, dict):
            self._send_json(400, {"error": "Provide a public GitHub pull request URL and a test plan."})
            return
        try:
            patch, pull_request = fetch_public_pull_request_patch(pr_url)
            review = review_pull_request_patch(patch, plan)
            self._send_json(200, {"pull_request": pull_request, "review": review})
        except PullRequestReviewError as exc:
            self._send_json(502, {"error": str(exc)})

    def _read_json(self) -> dict:
        raw_length = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
        except ValueError as exc:
            raise ValueError("Invalid content length.") from exc
        if length <= 0 or length > 100_000:
            raise ValueError("Request body must be between 1 byte and 100 KB.")
        payload = json.loads(self.rfile.read(length))
        if not isinstance(payload, dict):
            raise ValueError("Request JSON must be an object.")
        return payload

    def _send_json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, default=str).encode("utf-8")
        self._send_bytes(status, data, "application/json; charset=utf-8")

    def _send_bytes(self, status: int, data: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:
        print(f"[dashboard] {format % args}")


def run_dashboard(port: int = 8765, host: str = "127.0.0.1", public_demo: bool = False) -> None:
    """Serve a live local dashboard or a safe, read-only hosted preview."""
    server = ThreadingHTTPServer((host, port), DashboardHandler)
    server.public_demo = public_demo
    print(f"TestPulse dashboard: http://{host}:{server.server_port}")
    if public_demo:
        print("Public demo mode: sample data only; execution and AI generation are disabled.")
    else:
        print("Local demo mode. Do not expose this server to the public internet.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping TestPulse dashboard.")
    finally:
        server.server_close()


def _dashboard_state(public_demo: bool = False) -> dict:
    sample_dir = _PUBLIC_SAMPLE_DIR if public_demo else PROJECT_ROOT / "examples"
    requirement = (sample_dir / "b2b_trial_activation_requirement.md").read_text(encoding="utf-8")
    context = (sample_dir / "b2b_trial_activation_context.md").read_text(encoding="utf-8")
    sample_plan = json.loads((sample_dir / "b2b_trial_activation_plan.json").read_text(encoding="utf-8"))
    if public_demo:
        latest = _read_report(sample_dir / "demo-pass-results.json")
        failure = _read_report(sample_dir / "demo-failure-results.json")
    else:
        latest = _read_report(PROJECT_ROOT / _PASS_REPORT)
        failure = _read_report(PROJECT_ROOT / _FAILURE_REPORT)
    return {
        "scenario_name": "B2B SaaS trial activation",
        "requirement": requirement,
        "context": context,
        "sample_plan": sample_plan,
        "sample_pr_review": json.loads((sample_dir / "b2b_trial_activation_pr_review.json").read_text(encoding="utf-8")),
        "latest_run": latest,
        "failure_run": failure,
        "llm_ready": not public_demo and bool(os.environ.get("OPENAI_API_KEY")) and importlib.util.find_spec("openai") is not None,
        "llm_key_present": not public_demo and bool(os.environ.get("OPENAI_API_KEY")),
        "read_only": public_demo,
    }


def _read_report(path: Path) -> dict | None:
    try:
        report = parse_report(path)
    except (OSError, ReportParseError):
        return None
    return {
        "summary": asdict(report.summary),
        "tests": [_test_row(test, report) for test in report.tests],
    }


def _test_row(test, report: TestRunReport) -> dict:
    row = {
        "name": test.test_name,
        "node_id": test.node_id,
        "status": test.status,
        "phase": test.failure_phase,
        "duration_seconds": test.duration_seconds,
        "error_message": test.error_message,
    }
    if test.status == "failed":
        classification = classify_failure(test)
        row["category"] = classification.category.value
        row["confidence"] = classification.confidence
        row["evidence"] = classification.evidence
        row["uncertainty"] = classification.uncertainty
    return row


def _static_file(request_path: str, public_demo: bool = False) -> Path | None:
    if request_path in {"/", "/index.html"}:
        return PROJECT_ROOT / "dashboard/index.html"
    if request_path.startswith("/assets/"):
        candidate = (PROJECT_ROOT / "dashboard/assets" / request_path.removeprefix("/assets/")).resolve()
        return candidate if candidate.is_relative_to(PROJECT_ROOT / "dashboard/assets") else None
    demo_root = PROJECT_ROOT / "dashboard/launchpad" if public_demo else PROJECT_ROOT / "demo_app"
    if request_path == "/demo" or request_path == "/demo/":
        return demo_root / "index.html"
    if request_path.startswith("/demo/"):
        candidate = (demo_root / request_path.removeprefix("/demo/")).resolve()
        return candidate if candidate.is_relative_to(demo_root) else None
    return None
