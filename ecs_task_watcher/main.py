
import os
import time
import boto3
from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from ecs_task_watcher.models.incident import ResolveRequest, IncidentResponse
from ecs_task_watcher.incidents import get_all_incidents, get_incident, resolve_incident
from ecs_task_watcher.watcher import process_task_failure
from ecs_task_watcher.models.watcher import ECSTaskEvent
from ecs_task_watcher.core.logger import Logger


logger = Logger(__name__)

# 10 calls per minute per client IP — not user-configurable
limiter = Limiter(key_func=get_remote_address)

# per-task-ARN cooldown: 5 minutes between re-processing the same ARN
_arn_last_seen: dict[str, float] = {}
_ARN_COOLDOWN = 300  # seconds



#TODO: Adding Promethues
# Adding api security HTTP bearer auth
# ============================================================================
# Create FastAPI App
# ============================================================================
app = FastAPI(
    title="ECS Task Watcher",
    description="Monitor and notify on ECS task failures",
    version="0.1.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# ============================================================================
# Global Exceptions
# ============================================================================
@app.exception_handler(RequestValidationError)
def validation_error_handler(request, exc):
    logger.error("Invalid request payload", error=str(exc))
    return JSONResponse(
        status_code=422,
        content={"error": "Invalid request payload", "details": str(exc)}
    )

@app.exception_handler(Exception)
def global_error_handler(request, exc):
    logger.error("Unhandled exception", error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"}
    )


# ============================================================================
# Routes for Health Check endponits
# ============================================================================
# simple liveness check, returns ok if the process is running
@app.get("/health", summary="Health check", description="Returns the health status of the service")
def health():
    return {"status": "ok"}

# readiness check, validates dependencies before the container accepts traffic
@app.get("/ready", summary="Readiness check", description="Checks dependencies before accepting traffic")
def ready():
    checks = {}

    # check dynamodb is reachable and the table exists
    try:
        client = boto3.client("dynamodb", region_name=os.environ.get("AWS_REGION", "us-east-1"))
        client.describe_table(TableName=os.environ.get("DYNAMODB_TABLE", "platform-sentinel-incidents"))
        checks["dynamodb"] = "ok"
    except Exception:
        checks["dynamodb"] = "unavailable"

    # check the anthropic api key is configured and has the right format
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if api_key and api_key.startswith("sk-ant-"):
        checks["anthropic"] = "ok"
    else:
        checks["anthropic"] = "not configured"

    failed = [k for k, v in checks.items() if v != "ok"]
    if failed:
        logger.warning("Readiness check failed", failed=failed)
        return JSONResponse(status_code=503, content={"status": "not ready", "checks": checks})

    return {"status": "ready", "checks": checks}

# ============================================================================
# Routes for service endponits
# ============================================================================

# receives ecs task failure events from eventbridge and creates an incident
@app.post("/events/task-failure", summary="Receive events from EventBridge for task failure", description="Receives ECS task state change events from EventBridge. In production this endpoint is triggered automatically by an EventBridge rule when an ECS task fails.")
@limiter.limit("10/minute")
def post_logs(request: Request, event: ECSTaskEvent):
    now = time.monotonic()
    last = _arn_last_seen.get(event.taskArn)
    if last is not None and (now - last) < _ARN_COOLDOWN:
        remaining = int(_ARN_COOLDOWN - (now - last))
        raise HTTPException(
            status_code=429,
            detail={"error": "Task ARN already processed recently", "retry_after_seconds": remaining}
        )
    _arn_last_seen[event.taskArn] = now

    logger.info("EventBridge event received", task_arn=event.taskArn)
    incident_id = process_task_failure(event)
    return {"message": "Incident created", "incident_id": incident_id}

# returns all incidents, supports filtering by status, service name, and limit
@app.get("/incidents", response_model=list[IncidentResponse], summary="List all incidents", description="Returns all ECS task failure incidents stored in DynamoDB")
def list_incidents(
    status: str | None = Query(None, description="Filter by status"),
    limit: int = Query(50, description="Max number of incidents to return"),
    service_name: str | None = Query(None, description="Filter by service name")
    ):
    return get_all_incidents(status=status, limit=limit, service_name=service_name)

# returns a single incident by id including the bedrock ai summary
@app.get("/incidents/{incident_id}", response_model=IncidentResponse, summary="Get incident", description="Returns a single incident with its Bedrock plain English summary")
def get_one_incident(incident_id: str):
    incident = get_incident(incident_id)
    if not incident:
        logger.warning("Incident not found", incident_id=incident_id)
        raise HTTPException(
            status_code=404,
            detail={"error": "Incident not found", "incident_id": incident_id}
        )
    return incident

# resolves an incident, blocks if already resolved to prevent duplicate updates
@app.post("/incidents/{incident_id}/resolve", summary="Resolve incident", description="Marks an incident as resolved")
def resolve(incident_id: str, body: ResolveRequest):
    # fetch first so we can block if already resolved before attempting the update
    incident = get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail={"error": "Incident not found", "incident_id": incident_id})
    if incident["status"] == "resolved":
        raise HTTPException(status_code=409, detail={"error": "Incident already resolved", "incident_id": incident_id})
    result = resolve_incident(incident_id, body)
    logger.info("Incident resolved successfully", incident_id=incident_id)
    return result

@app.get("/services", summary="List watched services", description="Returns all ECS services currently being monitored")
def list_services():
    return get_watched_services()

@app.get("/services/{service_name}/incidents", summary="Get service incidents", description="Returns all incidents for a specific ECS service")
def service_incidents(service_name: str):
    return get_service_incidents(service_name)




     
# ============================================================================
# Main Entry Point
# ============================================================================
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
    )
