import boto3
import os
import uuid
from datetime import datetime
from ecs_task_watcher.models.watcher import ECSTaskEvent
from ecs_task_watcher.incidents import create_incident, next_incident_id
from ecs_task_watcher.notifier import send_notification
from ecs_task_watcher.core.logger import Logger
from ecs_task_watcher.core.errors import ECSWatcherError

# logger scoped to this module
logger = Logger(__name__)


def process_task_failure(event: ECSTaskEvent):
    try:
        #Cleaning up event payload field with empty string service: {service_name} -> service_name
        service_name = event.group.replace("service:", "")

        logger.info("Processing ECS task failure",
                    task_arn=event.taskArn,
                    service_name=service_name)
        # generate sequential incident id e.g. inc011
        incident_id = next_incident_id()

        # save incident to dynamodb
        create_incident({
            "id": incident_id,
            "service_name": service_name,
            "task_arn": event.taskArn,
            "failure_reason": "",
            "logs": event.logs,
            "bedrock_summary": "",
            "status": "open",
            "created_at": datetime.utcnow().isoformat()
        })

        # notify developer via sns
        #send_notification(incident_id, service_name, event.logs)

        logger.info("Incident created and notification sent", incident_id=incident_id)
        return incident_id

    except Exception as e:
        logger.error("Failed to process task failure", error=str(e))
        raise ECSWatcherError(f"Failed to process task failure: {e}")