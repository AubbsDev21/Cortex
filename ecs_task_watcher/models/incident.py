from pydantic import BaseModel
from typing import Optional
from enum import Enum


# incoming resolve request body from the cli
class ResolveRequest(BaseModel):
    resolved_by: str
    failure_reason: str
    notes: Optional[str] = None

# what the service sends back to the cli
class IncidentResponse(BaseModel):
    id: str
    service_name: str
    task_arn: str
    failure_reason: Optional[str] = None
    logs: str
    bedrock_summary: Optional[str] = None
    status: str
    created_at: str
    resolved_at: Optional[str] = None
    resolved_by: Optional[str] = None
    notes: Optional[str] = None

class ServiceSummary(BaseModel):
    service_name: str
    cluster: str
    open_incidents: int
    last_failure: Optional[str] = None

