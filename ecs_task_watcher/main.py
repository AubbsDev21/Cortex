"""Main FastAPI application."""

from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from ecs_task_watcher.models.incident import ResolveRequest
from ecs_task_watcher.incidents import get_all_incidents, get_incident, resolve_incident
from ecs_task_watcher.watcher import process_task_failure
from ecs_task_watcher.models.watcher import ECSTaskEvent
from ecs_task_watcher.core.logger import Logger


logger = Logger(__name__)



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
# Routes for service endponits
# ============================================================================
@app.get("/health", summary="Health check", description="Returns the health status of the service")
def health():
    return {"status": "ok"}

@app.post("/events/task-failure", summary="Receive events from EventBridge for task failure", description="Receives ECS task state change events from EventBridge. In production this endpoint is triggered automatically by an EventBridge rule when an ECS task fails.")
def post_logs(event: ECSTaskEvent):
    logger.info("EventBridge events revcieved", task_arn=event.taskArn)
    incident_id = process_task_failure(event)
    return {"message": "Incident created", "incident_id": incident_id}

@app.get("/incidents", summary="List all incidents", description="Returns all ECS task failure incidents stored in DynamoDB")
def list_incidents(
    status: str | None = Query(None, description="Filter by status"),
    limit: int = Query(50, description="Max number of incidents to return"),
    service_name: str | None = Query(None, description="Filter by service name")
    ):
    
    return get_all_incidents(status=status, limit=limit, service_name=service_name)

@app.get("/incidents/{incident_id}", summary="Get incident", description="Returns a single incident with its Bedrock plain English summary")
def get_one_incident(incident_id: str):
    incident = get_incident(incident_id)
    if not incident:
        logger.warning("Incident not found", incident_id=incident_id)
        raise HTTPException(
            status_code=404,
            detail={"error": "Incident not found", "incident_id": incident_id}
        )
    return incident

@app.post("/incidents/{incident_id}/resolve", summary="Resolve incident", description="Marks an incident as resolved")
def resolve(incident_id: str, body: ResolveRequest):
    result = resolve_incident(incident_id, body)
    # check if already resolved — no point resolving twice
    if incident["status"]["S"] == "resolved":
        raise HTTPException(
            status_code=409,  # 409 = conflict
            detail={"error": "Incident already resolved", "incident_id": incident_id}
        )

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
