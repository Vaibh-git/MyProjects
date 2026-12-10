"""Minimal, credential-safe client for a preconfigured private Jenkins job."""

from __future__ import annotations

import base64
import json
import os
import ipaddress
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener


class JenkinsIntegrationError(ValueError):
    """Raised when Jenkins is missing, unreachable, or returns unusable data."""


@dataclass(frozen=True)
class JenkinsSettings:
    base_url: str
    job_path: str
    user: str
    api_token: str
    trigger_enabled: bool = False

    @classmethod
    def from_env(cls) -> "JenkinsSettings | None":
        values = (
            os.environ.get("TESTPULSE_JENKINS_URL", "").strip(),
            os.environ.get("TESTPULSE_JENKINS_JOB", "").strip().strip("/"),
            os.environ.get("TESTPULSE_JENKINS_USER", "").strip(),
            os.environ.get("TESTPULSE_JENKINS_API_TOKEN", "").strip(),
        )
        if not any(values):
            return None
        if not all(values):
            required = ("TESTPULSE_JENKINS_URL", "TESTPULSE_JENKINS_JOB", "TESTPULSE_JENKINS_USER", "TESTPULSE_JENKINS_API_TOKEN")
            missing = ", ".join(name for name, value in zip(required, values) if not value)
            raise JenkinsIntegrationError(f"Configure these Jenkins settings locally: {missing}.")
        parsed = urlparse(values[0])
        local_http = parsed.scheme == "http" and _is_loopback_host(parsed.hostname)
        if ((parsed.scheme != "https" and not local_http) or not parsed.hostname or parsed.username or parsed.password
                or parsed.query or parsed.fragment):
            raise JenkinsIntegrationError("Jenkins URL must use HTTPS, except HTTP on localhost/loopback, and must not embed credentials or query parameters.")
        parts = values[1].split("/")
        if any(part in {"", ".", ".."} for part in parts):
            raise JenkinsIntegrationError("Jenkins job path must be a job name or slash-separated folder/job path.")
        trigger_enabled = os.environ.get("TESTPULSE_JENKINS_ALLOW_BUILD_TRIGGER", "").strip().lower() == "true"
        return cls(values[0].rstrip("/"), values[1], values[2], values[3], trigger_enabled)


class JenkinsClient:
    def __init__(self, settings: JenkinsSettings, *, opener=None):
        self.settings = settings
        self.opener = opener or build_opener(_SameOriginRedirects(settings.base_url))
        parsed = urlparse(settings.base_url)
        self.origin = f"{parsed.scheme}://{parsed.netloc}"
        job_segments = "/".join(f"job/{quote(part, safe='')}" for part in settings.job_path.split("/"))
        self.job_url = f"{settings.base_url}/{job_segments}"
        token = base64.b64encode(f"{settings.user}:{settings.api_token}".encode("utf-8")).decode("ascii")
        self._authorization = f"Basic {token}"

    @classmethod
    def from_env(cls, *, opener=None) -> "JenkinsClient | None":
        settings = JenkinsSettings.from_env()
        return cls(settings, opener=opener) if settings else None

    def status(self) -> dict:
        job = self._json(self.job_url + "/api/json?tree=name,url,lastBuild[number,result,building,timestamp,duration,url]")
        latest = job.get("lastBuild")
        build = None
        if latest:
            build = self._json(latest["url"].rstrip("/") + "/api/json?tree=number,result,building,timestamp,duration,url")
            try:
                report = self._json(latest["url"].rstrip("/") + "/testReport/api/json?tree=failCount,skipCount,totalCount,suites[name,cases[name,className,status,errorDetails]]")
            except JenkinsIntegrationError as exc:
                if "HTTP 404" not in str(exc):
                    raise
                report = None
            build["test_report"] = _summarize_test_report(report) if report else None
        return {
            "configured": True,
            "can_trigger": self.settings.trigger_enabled,
            "job_name": job.get("name", self.settings.job_path.split("/")[-1]),
            "job_url": _safe_same_origin_url(self.origin, job.get("url", self.job_url)),
            "last_build": _safe_build(build, self.origin),
        }

    def trigger(self) -> dict:
        if not self.settings.trigger_enabled:
            raise JenkinsIntegrationError("Jenkins job triggering is disabled. Set TESTPULSE_JENKINS_ALLOW_BUILD_TRIGGER=true after confirming the configured job only runs intended checks.")
        crumb_headers = self._crumb_headers()
        request = Request(self.job_url + "/build?delay=0sec", data=b"", method="POST", headers=crumb_headers)
        try:
            with self.opener.open(request, timeout=12) as response:
                location = response.headers.get("Location")
                queue_url = _safe_same_origin_url(self.origin, location) if location else None
                return {"queued": True, "job_name": self.settings.job_path.split("/")[-1], "queue_url": queue_url}
        except HTTPError as exc:
            raise _http_error(exc) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise JenkinsIntegrationError("Could not reach the configured Jenkins server to start the job.") from exc

    def _crumb_headers(self) -> dict[str, str]:
        headers = {}
        try:
            crumb = self._json(self.settings.base_url + "/crumbIssuer/api/json")
        except JenkinsIntegrationError as exc:
            if "HTTP 404" in str(exc):
                return headers
            raise
        field = crumb.get("crumbRequestField")
        value = crumb.get("crumb")
        if isinstance(field, str) and isinstance(value, str) and field and value:
            headers[field] = value
        return headers

    def _json(self, url: str) -> dict:
        safe_url = _safe_same_origin_url(self.origin, url)
        request = Request(safe_url, headers={"Authorization": self._authorization, "Accept": "application/json", "User-Agent": "TestPulse-Jenkins"})
        try:
            with self.opener.open(request, timeout=12) as response:
                raw = response.read(1_000_001)
        except HTTPError as exc:
            raise _http_error(exc) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise JenkinsIntegrationError("Could not reach the configured Jenkins server.") from exc
        if len(raw) > 1_000_000:
            raise JenkinsIntegrationError("Jenkins returned a response larger than the 1 MB limit.")
        try:
            value = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise JenkinsIntegrationError("Jenkins returned invalid JSON. Check the configured API endpoint.") from exc
        if not isinstance(value, dict):
            raise JenkinsIntegrationError("Jenkins returned an unexpected response format.")
        return value


class _SameOriginRedirects(HTTPRedirectHandler):
    def __init__(self, base_url: str):
        parsed = urlparse(base_url)
        self.origin = (parsed.scheme, parsed.hostname, parsed.port)

    def redirect_request(self, request, response, code, message, headers, new_url):
        parsed = urlparse(new_url)
        if (parsed.scheme, parsed.hostname, parsed.port) != self.origin or parsed.username or parsed.password:
            raise JenkinsIntegrationError("Jenkins redirected outside its configured origin; request stopped.")
        return super().redirect_request(request, response, code, message, headers, new_url)


def _is_loopback_host(host: str | None) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host or "").is_loopback
    except ValueError:
        return False


def _safe_same_origin_url(origin: str, url: str) -> str:
    parsed_origin = urlparse(origin)
    parsed = urlparse(url)
    if parsed.scheme not in {"", parsed_origin.scheme} or parsed.hostname not in {None, parsed_origin.hostname}:
        raise JenkinsIntegrationError("Jenkins returned a link outside its configured server; request stopped.")
    if parsed.port not in {None, parsed_origin.port} or parsed.username or parsed.password:
        raise JenkinsIntegrationError("Jenkins returned an unsafe server link; request stopped.")
    if url.startswith("/"):
        base_path = urlparse(origin).path
        return origin + base_path + url if base_path else origin + url
    return url if parsed.scheme else origin + "/" + url.lstrip("/")


def _summarize_test_report(report: dict) -> dict:
    cases = []
    for suite in report.get("suites", []):
        for case in suite.get("cases", []):
            if len(cases) >= 300:
                break
            cases.append({
                "name": case.get("name", "Unknown test"),
                "class_name": case.get("className", ""),
                "status": case.get("status", "UNKNOWN"),
                "error": case.get("errorDetails", ""),
            })
    return {
        "total": int(report.get("totalCount", len(cases)) or 0),
        "failed": int(report.get("failCount", 0) or 0),
        "skipped": int(report.get("skipCount", 0) or 0),
        "cases": cases,
    }


def _safe_build(build: dict | None, origin: str) -> dict | None:
    if not build:
        return None
    result = {key: build.get(key) for key in ("number", "result", "building", "timestamp", "duration")}
    if build.get("url"):
        result["url"] = _safe_same_origin_url(origin, build["url"])
    result["test_report"] = build.get("test_report")
    return result


def _http_error(exc: HTTPError) -> JenkinsIntegrationError:
    if exc.code == 401 or exc.code == 403:
        return JenkinsIntegrationError("Jenkins rejected the configured API credentials or job permission.")
    if exc.code == 404:
        return JenkinsIntegrationError("Jenkins job or JUnit test report was not found. Check the configured job path and install the JUnit plugin for test results.")
    return JenkinsIntegrationError(f"Jenkins returned HTTP {exc.code}.")
