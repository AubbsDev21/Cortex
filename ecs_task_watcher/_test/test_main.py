import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from ecs_task_watcher.main import app

client = TestClient(app)

# shared mock incident used across multiple tests
MOCK_INCIDENT = {
    "id": "inc001",
    "service_name": "payment-service",
    "task_arn": "arn:aws:ecs:us-east-1:123456789:task/payment-service/abc001",
    "failure_reason": "",
    "logs": "FATAL: OutOfMemoryError: Java heap space",
    "bedrock_summary": "The payment-service ran out of memory during batch processing.",
    "status": "open",
    "created_at": "2026-04-20T02:14:00.000Z",
    "resolved_at": None,
    "resolved_by": None,
    "notes": None
}


# ============================================================================
# Health
# ============================================================================
def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ============================================================================
# Ready
# ============================================================================
def test_ready_returns_200_when_all_checks_pass():
    with patch("ecs_task_watcher.main.boto3.client") as mock_boto, \
         patch.dict("os.environ", {"ANTHROPIC_API_KEY": "sk-ant-valid-key"}):
        mock_boto.return_value.describe_table.return_value = {}
        response = client.get("/ready")
        assert response.status_code == 200
        assert response.json()["status"] == "ready"
        assert response.json()["checks"]["dynamodb"] == "ok"
        assert response.json()["checks"]["anthropic"] == "ok"


def test_ready_returns_503_when_dynamodb_unavailable():
    with patch("ecs_task_watcher.main.boto3.client") as mock_boto, \
         patch.dict("os.environ", {"ANTHROPIC_API_KEY": "sk-ant-valid-key"}):
        # simulate dynamodb being unreachable
        mock_boto.return_value.describe_table.side_effect = Exception("Connection refused")
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json()["checks"]["dynamodb"] == "unavailable"


def test_ready_returns_503_when_anthropic_key_missing():
    with patch("ecs_task_watcher.main.boto3.client") as mock_boto, \
         patch.dict("os.environ", {}, clear=True):
        mock_boto.return_value.describe_table.return_value = {}
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json()["checks"]["anthropic"] == "not configured"


def test_ready_returns_503_when_anthropic_key_invalid_format():
    with patch("ecs_task_watcher.main.boto3.client") as mock_boto, \
         patch.dict("os.environ", {"ANTHROPIC_API_KEY": "not-a-real-key"}):
        mock_boto.return_value.describe_table.return_value = {}
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json()["checks"]["anthropic"] == "not configured"


# ============================================================================
# POST /events/task-failure
# ============================================================================
def test_post_task_failure_creates_incident():
    with patch("ecs_task_watcher.main.process_task_failure", return_value="inc011") as mock_process:
        response = client.post("/events/task-failure", json={
            "taskArn": "arn:aws:ecs:us-east-1:123456789:task/checkout-service/def001",
            "group": "service:checkout-service",
            "logs": "FATAL: OutOfMemoryError",
            "lastStatus": "STOPPED"
        })
        assert response.status_code == 200
        assert response.json() == {"message": "Incident created", "incident_id": "inc011"}
        mock_process.assert_called_once()


def test_post_task_failure_returns_500_when_processing_fails():
    # raise_server_exceptions=False lets the global error handler return 500
    # instead of testclient re-raising the exception
    error_client = TestClient(app, raise_server_exceptions=False)
    with patch("ecs_task_watcher.main.process_task_failure", side_effect=Exception("DynamoDB error")):
        response = error_client.post("/events/task-failure", json={
            "taskArn": "arn:aws:ecs:us-east-1:123456789:task/checkout-service/def001",
            "group": "service:checkout-service",
            "logs": "FATAL: OutOfMemoryError",
            "lastStatus": "STOPPED"
        })
        assert response.status_code == 500


def test_post_task_failure_returns_422_when_payload_invalid():
    # missing required field taskArn
    response = client.post("/events/task-failure", json={
        "group": "service:checkout-service"
    })
    assert response.status_code == 422


# ============================================================================
# GET /incidents
# ============================================================================
def test_list_incidents_returns_all():
    with patch("ecs_task_watcher.main.get_all_incidents", return_value=[MOCK_INCIDENT]):
        response = client.get("/incidents")
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["id"] == "inc001"


def test_list_incidents_filters_by_status():
    with patch("ecs_task_watcher.main.get_all_incidents", return_value=[MOCK_INCIDENT]) as mock_get:
        response = client.get("/incidents?status=open")
        assert response.status_code == 200
        mock_get.assert_called_once_with(status="open", limit=50, service_name=None)


def test_list_incidents_filters_by_service_name():
    with patch("ecs_task_watcher.main.get_all_incidents", return_value=[MOCK_INCIDENT]) as mock_get:
        response = client.get("/incidents?service_name=payment-service")
        assert response.status_code == 200
        mock_get.assert_called_once_with(status=None, limit=50, service_name="payment-service")


def test_list_incidents_returns_empty_list():
    with patch("ecs_task_watcher.main.get_all_incidents", return_value=[]):
        response = client.get("/incidents")
        assert response.status_code == 200
        assert response.json() == []


# ============================================================================
# GET /incidents/{incident_id}
# ============================================================================
def test_get_incident_returns_incident():
    with patch("ecs_task_watcher.main.get_incident", return_value=MOCK_INCIDENT):
        response = client.get("/incidents/inc001")
        assert response.status_code == 200
        assert response.json()["id"] == "inc001"
        assert response.json()["service_name"] == "payment-service"


def test_get_incident_returns_404_when_not_found():
    with patch("ecs_task_watcher.main.get_incident", return_value=None):
        response = client.get("/incidents/inc999")
        assert response.status_code == 404
        assert response.json()["detail"]["error"] == "Incident not found"


# ============================================================================
# POST /incidents/{incident_id}/resolve
# ============================================================================
def test_resolve_incident_returns_success():
    with patch("ecs_task_watcher.main.get_incident", return_value=MOCK_INCIDENT), \
         patch("ecs_task_watcher.main.resolve_incident", return_value={"message": "Incident inc001 resolved"}):
        response = client.post("/incidents/inc001/resolve", json={
            "resolved_by": "jane.doe",
            "failure_reason": "OOM kill due to batch job",
            "notes": "increased task memory to 2GB"
        })
        assert response.status_code == 200
        assert response.json() == {"message": "Incident inc001 resolved"}


def test_resolve_incident_returns_404_when_not_found():
    with patch("ecs_task_watcher.main.get_incident", return_value=None):
        response = client.post("/incidents/inc999/resolve", json={
            "resolved_by": "jane.doe",
            "failure_reason": "OOM kill",
            "notes": ""
        })
        assert response.status_code == 404


def test_resolve_incident_returns_409_when_already_resolved():
    resolved_incident = {**MOCK_INCIDENT, "status": "resolved"}
    with patch("ecs_task_watcher.main.get_incident", return_value=resolved_incident):
        response = client.post("/incidents/inc001/resolve", json={
            "resolved_by": "jane.doe",
            "failure_reason": "OOM kill",
            "notes": ""
        })
        assert response.status_code == 409


def test_resolve_incident_returns_422_when_body_invalid():
    # missing required fields resolved_by and failure_reason
    response = client.post("/incidents/inc001/resolve", json={
        "notes": "some notes"
    })
    assert response.status_code == 422
