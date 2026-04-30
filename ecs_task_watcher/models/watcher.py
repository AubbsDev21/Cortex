from pydantic import BaseModel
from typing import Optional


class ECSTaskEvent(BaseModel):
    taskArn: str
    group: str                          # format: "service:service-name"
    stoppedReason: str
    logs: Optional[str] = "No logs available"
    cluster: Optional[str] = None
    lastStatus: Optional[str] = None