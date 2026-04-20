from pydantic import BaseModel
from typing import Optional
from enum import Enum

class IncidentStatus(str, Enum):
    OPEN = "open"
    RESOLVED = "resolved"

#This is the incoming from the CLI service - reslove the reqeust body
class ResolveRequest(BaseModel):
    resloved_by: str
    notes: Optional[str] = None

# What the Service sends back to the CLI
class IncidentResponse(BaseModel):
    id: str
    service_name: str
    task_arn: str
    failure_reason: str
    bedrock_summary: str
    status: IncidentStatus = IncidentStatus.OPEN
    created_at: str
    resolved_at: Optional[str] = None
    resolved_by: Optional[str] = None
    notes: Optional[str] = None

class ServiceSummary(BaseModel):
    service_name: str
    cluster: str
    open_incidents: int
    last_failure: Optional[str] = None

