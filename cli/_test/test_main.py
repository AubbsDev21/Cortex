import httpx
import pytest
from unittest.mock import MagicMock, patch
from typer.testing import CliRunner

from sentinel_cli.main import app

runner = CliRunner()


def mock_response(json_data, status_code=200):
    resp = MagicMock()
    resp.json.return_value = json_data
    resp.status_code = status_code
    resp.is_success = status_code < 300
    return resp


# ============================================================================
# _get_base_url
# ============================================================================

def test_missing_base_url_exits(monkeypatch):
    monkeypatch.delenv("BASE_URL", raising=False)
    result = runner.invoke(app, ["health"])
    assert result.exit_code == 1
    assert "BASE_URL" in result.output


# ============================================================================
# health
# ============================================================================

def test_health_success(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.get.return_value = mock_response({"status": "ok"})
        result = runner.invoke(app, ["health"])
    assert result.exit_code == 0
    assert "ok" in result.output


def test_health_connection_error(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.get.side_effect = httpx.RequestError("Connection refused")
        result = runner.invoke(app, ["health"])
    assert result.exit_code == 1
    assert "Could not reach" in result.output


def test_health_http_error(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        err_resp = MagicMock()
        err_resp.status_code = 503
        mock_client.get.side_effect = httpx.HTTPStatusError(
            "Service Unavailable", request=MagicMock(), response=err_resp
        )
        result = runner.invoke(app, ["health"])
    assert result.exit_code == 1
    assert "503" in result.output


# ============================================================================
# incidents
# ============================================================================

INCIDENT_ROW = {
    "id": "inc001",
    "service_name": "payment-service",
    "status": "open",
    "logs": "OOM kill",
    "bedrock_summary": "Memory exceeded",
    "created_at": "2026-05-10T00:00:00",
}


def test_incidents_success(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.get.return_value = mock_response([INCIDENT_ROW])
        result = runner.invoke(app, ["incidents"])
    assert result.exit_code == 0
    mock_client.get.assert_called_once()
    _, kwargs = mock_client.get.call_args
    assert kwargs["params"]["limit"] == 9


def test_incidents_with_filters(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.get.return_value = mock_response([INCIDENT_ROW])
        result = runner.invoke(app, ["incidents", "--status", "open", "--limit", "5"])
    assert result.exit_code == 0
    _, kwargs = mock_client.get.call_args
    assert kwargs["params"]["status"] == "open"
    assert kwargs["params"]["limit"] == 5


def test_incidents_connection_error(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.get.side_effect = httpx.RequestError("timed out")
        result = runner.invoke(app, ["incidents"])
    assert result.exit_code == 1
    assert "Could not reach" in result.output


# ============================================================================
# inspect
# ============================================================================

INCIDENT_DETAIL = {
    "id": "inc001",
    "service_name": "payment-service",
    "status": "open",
    "created_at": "2026-05-10T00:00:00",
    "failure_reason": "OOM",
    "resolved_by": None,
    "bedrock_summary": "Memory exceeded",
}


def test_inspect_success(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.get.return_value = mock_response(INCIDENT_DETAIL)
        result = runner.invoke(app, ["inspect", "inc001"])
    assert result.exit_code == 0


def test_inspect_not_found(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.get.return_value = mock_response({}, status_code=404)
        result = runner.invoke(app, ["inspect", "inc999"])
    assert result.exit_code == 1
    assert "not found" in result.output


# ============================================================================
# resolve
# ============================================================================

RESOLVE_ARGS = [
    "resolve", "inc001",
    "--failure-reason", "OOM kill due to batch job",
    "--resolved-by", "john.doe",
]


def test_resolve_success(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.post.return_value = mock_response({"status": "resolved"})
        result = runner.invoke(app, RESOLVE_ARGS)
    assert result.exit_code == 0
    assert "resolved successfully" in result.output


def test_resolve_not_found(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.post.return_value = mock_response({}, status_code=404)
        result = runner.invoke(app, RESOLVE_ARGS)
    assert result.exit_code == 1
    assert "not found" in result.output


def test_resolve_already_resolved(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.post.return_value = mock_response({}, status_code=409)
        result = runner.invoke(app, RESOLVE_ARGS)
    assert result.exit_code == 1
    assert "already resolved" in result.output


# ============================================================================
# trigger
# ============================================================================

TRIGGER_ARGS = [
    "trigger",
    "--task-arn", "arn:aws:ecs:us-east-1:123456789:task/payment-service/abc001",
    "--group", "service:payment-service",
    "--logs", "FATAL: OutOfMemoryError",
]


def test_trigger_success(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.post.return_value = mock_response({"incident_id": "inc001"})
        result = runner.invoke(app, TRIGGER_ARGS)
    assert result.exit_code == 0
    _, kwargs = mock_client.post.call_args
    assert kwargs["json"]["lastStatus"] == "STOPPED"


def test_trigger_connection_error(monkeypatch):
    monkeypatch.setenv("BASE_URL", "http://localhost:8080")
    with patch("sentinel_cli.main.http_client") as mock_client:
        mock_client.post.side_effect = httpx.RequestError("Connection refused")
        result = runner.invoke(app, TRIGGER_ARGS)
    assert result.exit_code == 1
    assert "Could not reach" in result.output
