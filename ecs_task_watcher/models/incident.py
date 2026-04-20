from pydantic import BaseModel
from typing import Optional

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
    status: str
    created_at: str
    resolved_at: Optional[str] = None
    resolved_by: Optional[str] = None
    notes: Optional[str] = None

