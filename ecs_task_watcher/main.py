"""Main FastAPI application."""

import logging


from fastapi import FastAPI, Query, HTTPException
from ecs_task_watcher.models.incident import ResolveRequest, IncidentResponse
from ecs_task_watcher.incidents import get_all_incidents, get_incident, resolve_incident




# ============================================================================
# Create FastAPI App
# ============================================================================
app = FastAPI(
    title="ECS Task Watcher",
    description="Monitor and notify on ECS task failures",
    version="0.1.0",
)


# ============================================================================
# Routes
# ============================================================================

@app.get("/docs")
async def root():
    """Root endpoint."""
    return {"message": "ECS Task Watcher API", "docs": "/docs"}


@app.get("/health", summary="Health check", description="Returns the health status of the service")
def health():
    return {"status": "ok"}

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
        raise HTTPException(status_code=404, detail="Incident not found")
    return get_incident(incident_id)

@app.post("/incidents/{incident_id}/resolve", summary="Resolve incident", description="Marks an incident as resolved")
def resolve(incident_id: str, body: ResolveRequest):
     # if resolve fails return a 404
    result = resolve_incident(incident_id, body)
    if not result:
        raise HTTPException(status_code=404, detail="Incident not found")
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
        port=8000,
        reload=True,
    )
