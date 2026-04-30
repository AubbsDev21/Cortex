import boto3
import os
from ecs_task_watcher.core.logger import Logger
from ecs_task_watcher.core.errors import SNSNotificationError
from ecs_task_watcher.config import settings

logger = Logger(__name__)

region_name = os.environ.get("AWS_REGION", settings.aws_region)
client = boto3.client("sns", region_name=region_name)


def send_notification(incident_id: str, service_name: str, failure_reason: str):
    try:
        topic_arn = os.getenv("SNS_TOPIC_ARN")

        logger.info("Sending SNS notification", 
                    incident_id=incident_id, 
                    service_name=service_name)

        client.publish(
            TopicArn=topic_arn,
            Subject=f"ECS Task Failure — {service_name}",
            Message=f"""
            Platform Sentinel Alert

            Service:        {service_name}
            Incident ID:    {incident_id}
            Failure Reason: {failure_reason}

            To get the full analysis run:
            sentinel inspect {incident_id}

            Or hit the API:
            GET /incidents/{incident_id}
                        """
        )

        logger.info("SNS notification sent successfully", incident_id=incident_id)
        return {"message": f"Notification sent for incident {incident_id}"}

    except Exception as e:
        logger.error("Failed to send SNS notification", 
                     incident_id=incident_id, 
                     error=str(e))
        raise SNSNotificationError(f"Failed to send notification: {e}")