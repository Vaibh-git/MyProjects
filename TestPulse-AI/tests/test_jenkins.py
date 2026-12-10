import json
from urllib.error import HTTPError

import pytest

from app.jenkins import JenkinsClient, JenkinsIntegrationError, JenkinsSettings


class Response:
    def __init__(self, body=b"{}", headers=None):
        self.body = body
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return self.body


class FakeOpener:
    def __init__(self, routes):
        self.routes = routes
        self.requests = []

    def open(self, request, timeout):
        self.requests.append((request, timeout))
        route = self.routes.get(request.full_url)
        if isinstance(route, Exception):
            raise route
        if route is None:
            raise AssertionError("Unexpected Jenkins URL: " + request.full_url)
        return route


def settings(**updates):
    values = {
        "base_url": "https://jenkins.example/ci",
        "job_path": "ui-tests/nightly",
        "user": "testpulse",
        "api_token": "secret-token",
    }
    values.update(updates)
    return JenkinsSettings(**values)


def test_settings_require_complete_https_configuration(monkeypatch):
    for key in ("TESTPULSE_JENKINS_URL", "TESTPULSE_JENKINS_JOB", "TESTPULSE_JENKINS_USER", "TESTPULSE_JENKINS_API_TOKEN"):
        monkeypatch.delenv(key, raising=False)
    assert JenkinsClient.from_env() is None
    monkeypatch.setenv("TESTPULSE_JENKINS_URL", "http://jenkins.internal")
    monkeypatch.setenv("TESTPULSE_JENKINS_JOB", "job")
    monkeypatch.setenv("TESTPULSE_JENKINS_USER", "user")
    monkeypatch.setenv("TESTPULSE_JENKINS_API_TOKEN", "token")
    with pytest.raises(JenkinsIntegrationError, match="HTTPS"):
        JenkinsSettings.from_env()
    monkeypatch.setenv("TESTPULSE_JENKINS_URL", "http://localhost:8081")
    assert JenkinsSettings.from_env().base_url == "http://localhost:8081"


def test_settings_reject_embedded_credentials_and_traversal():
    import os

    original = {key: os.environ.get(key) for key in ("TESTPULSE_JENKINS_URL", "TESTPULSE_JENKINS_JOB", "TESTPULSE_JENKINS_USER", "TESTPULSE_JENKINS_API_TOKEN")}
    try:
        os.environ.update({"TESTPULSE_JENKINS_URL": "https://user:pass@jenkins.example", "TESTPULSE_JENKINS_JOB": "job", "TESTPULSE_JENKINS_USER": "u", "TESTPULSE_JENKINS_API_TOKEN": "t"})
        with pytest.raises(JenkinsIntegrationError, match="HTTPS"):
            JenkinsSettings.from_env()
        os.environ.update({"TESTPULSE_JENKINS_URL": "https://jenkins.example", "TESTPULSE_JENKINS_JOB": "folder/../job", "TESTPULSE_JENKINS_USER": "u", "TESTPULSE_JENKINS_API_TOKEN": "t"})
        with pytest.raises(JenkinsIntegrationError, match="job path"):
            JenkinsSettings.from_env()
    finally:
        for key, value in original.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def test_status_reads_maven_junit_summary_and_sends_basic_auth():
    client = JenkinsClient(settings(), opener=FakeOpener({
        "https://jenkins.example/ci/job/ui-tests/job/nightly/api/json?tree=name,url,lastBuild[number,result,building,timestamp,duration,url]": Response(json.dumps({
            "name": "nightly", "url": "https://jenkins.example/ci/job/ui-tests/job/nightly/",
            "lastBuild": {"number": 18, "url": "https://jenkins.example/ci/job/ui-tests/job/nightly/18/"},
        }).encode()),
        "https://jenkins.example/ci/job/ui-tests/job/nightly/18/api/json?tree=number,result,building,timestamp,duration,url": Response(json.dumps({
            "number": 18, "result": "UNSTABLE", "building": False,
            "url": "https://jenkins.example/ci/job/ui-tests/job/nightly/18/",
        }).encode()),
        "https://jenkins.example/ci/job/ui-tests/job/nightly/18/testReport/api/json?tree=failCount,skipCount,totalCount,suites[name,cases[name,className,status,errorDetails]]": Response(json.dumps({
            "totalCount": 3, "failCount": 1, "skipCount": 0,
            "suites": [{"name": "Maven", "cases": [{"name": "testLogin", "className": "AuthTests", "status": "FAILED", "errorDetails": "assertion mismatch"}]}],
        }).encode()),
    }))

    status = client.status()

    assert status["can_trigger"] is False
    assert status["last_build"]["test_report"]["failed"] == 1
    assert status["last_build"]["test_report"]["cases"][0]["class_name"] == "AuthTests"
    assert client.opener.requests[0][0].get_header("Authorization").startswith("Basic ")
    assert "secret-token" not in json.dumps(status)


def test_trigger_uses_crumb_and_reports_queue_location():
    opener = FakeOpener({
        "https://jenkins.example/ci/crumbIssuer/api/json": Response(json.dumps({
            "crumbRequestField": "Jenkins-Crumb", "crumb": "crumb-value",
        }).encode()),
        "https://jenkins.example/ci/job/ui-tests/job/nightly/build?delay=0sec": Response(
            b"", {"Location": "/ci/queue/item/27/"},
        ),
    })

    result = JenkinsClient(settings(trigger_enabled=True), opener=opener).trigger()

    request = opener.requests[-1][0]
    assert request.get_header("Jenkins-crumb") == "crumb-value"
    assert result["queued"] is True
    assert result["queue_url"] == "https://jenkins.example/ci/queue/item/27/"


def test_trigger_is_disabled_by_default():
    with pytest.raises(JenkinsIntegrationError, match="triggering is disabled"):
        JenkinsClient(settings()).trigger()


def test_reject_jenkins_links_that_escape_the_configured_origin():
    opener = FakeOpener({
        "https://jenkins.example/ci/job/ui-tests/job/nightly/api/json?tree=name,url,lastBuild[number,result,building,timestamp,duration,url]": Response(json.dumps({
            "name": "nightly", "url": "https://evil.example/steal", "lastBuild": None,
        }).encode()),
    })
    with pytest.raises(JenkinsIntegrationError, match="outside its configured server"):
        JenkinsClient(settings(), opener=opener).status()
