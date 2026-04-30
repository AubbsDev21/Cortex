import boto3
import os
import uuid
from datetime import datetime
from ecs_task_watcher.models.watcher import ECSTaskEvent
from ecs_task_watcher.incidents import create_incident
from ecs_task_watcher.notifier import send_notification
from ecs_task_watcher.config import settings
from ecs_task_watcher.core.logger import Logger
from ecs_task_watcher.core.errors import ECSWatcherError

# initialize logger class with current module name for log filtering
logger = Logger(__name__)


def process_task_failure(event: ECSTaskEvent):
    """
   
    """
    try:
        #Cleaning up event payload field with empty string service: {service_name} -> service_name
        service_name = event.group.replace("service:", "")

        logger.info("Processing ECS task failure",
                    task_arn=event.taskArn,
                    service_name=service_name)
        #Creating Id
        incident_id = str(uuid.uuid4())

        # write raw incident to DynamoDB
        create_incident({
            "id": incident_id,
            "service_name": service_name,
            "task_arn": event.taskArn,
            "failure_reason": event.stoppedReason,
            "logs": event.logs,
            "bedrock_summary": "",
            "status": "open",
            "created_at": datetime.utcnow().isoformat()
        })

        # init the function send_notification in notifier.py developer via SNS
        send_notification(incident_id, service_name, event.stoppedReason)

        logger.info("Incident created and notification sent", incident_id=incident_id)
        return incident_id

    except Exception as e:
        logger.error("Failed to process task failure", error=str(e))
        raise ECSWatcherError(f"Failed to process task failure: {e}")