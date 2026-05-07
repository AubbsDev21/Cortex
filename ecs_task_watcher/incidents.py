import boto3
import os
from datetime import datetime
from ecs_task_watcher.config import settings
from ecs_task_watcher.analyzer import analyze_logs
from ecs_task_watcher.models.incident import IncidentResponse, ResolveRequest
from ecs_task_watcher.core.logger import Logger 
from ecs_task_watcher.core.errors import DynamoDBError

logger = Logger(__name__)

region_name = os.environ.get("AWS_REGION", settings.aws_region)
TABLE_NAME = os.environ.get("DYNAMODB_TABLE", settings.dynamodb_table)
dynamodb = boto3.client("dynamodb", region_name=region_name)
logger.info("Initializing DynamoDB client", table=TABLE_NAME, region=settings.aws_region)



def get_all_incidents(status: str = None, limit: int = 50, service_name: str = None) -> list[IncidentResponse]:

    try:
        logger.info("Scanning DynamoDB table", table=TABLE_NAME, status_filter=status, service_filter=service_name, limit=limit)
        response =  dynamodb.scan(TableName=TABLE_NAME)
        incidents = response["Items"]

        if status:
            incidents = [i for i in incidents if i["status"]["S"] == status]

        if service_name:
            incidents = [i for i in incidents if i["service_name"]["S"] == service_name]

        logger.info("Successfully fetched incidents", table=TABLE_NAME, count=len(incidents))
        return incidents[:limit]

    except Exception as e:
        logger.error("Failed to scan DynamoDB table", table=TABLE_NAME, error=str(e), status_filter=status, service_filter=service_name)
        raise DynamoDBError(f"Failed to fetch incidents: {e}")

def get_incident(incident_id: str):
    try:
        logger.info("Fetching incident from DynamoDB", table=TABLE_NAME, incident_id=incident_id)
        response = dynamodb.get_item(
            TableName=TABLE_NAME,
            Key={"incident_id": {"S": incident_id}}
        )
        if "Item" not in response:
            logger.warning("Incident not found in DynamoDB", table=TABLE_NAME, incident_id=incident_id)
            return None

        logger.info("Successfully fetched incident", table=TABLE_NAME, incident_id=incident_id)
        return response.get("Item")

         # check if bedrock summary is empty — if so generate it now

    except Exception as e:
        logger.error("Failed to fetch incident from DynamoDB", table=TABLE_NAME, incident_id=incident_id, error=str(e))
        raise DynamoDBError(f"Failed to fetch incident: {e}")

def resolve_incident(incident_id: str, body):
    try:
        logger.info("Resolving incident in DynamoDB", table=TABLE_NAME, incident_id=incident_id, resolved_by=body.resolved_by)
        dynamodb.update_item(
            TableName=TABLE_NAME,
            Key={"incident_id": {"S": incident_id}},
            UpdateExpression="SET #s = :status, resolved_by = :resolved_by, notes = :notes",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":status": {"S": "resolved"},
                ":resolved_by": {"S": body.resolved_by},
                ":notes": {"S": body.notes or ""}
            }
        )
        logger.info("Successfully resolved incident", table=TABLE_NAME, incident_id=incident_id, resolved_by=body.resolved_by)
        return {"message": f"Incident {incident_id} resolved"}

    except Exception as e:
        logger.error("Failed to resolve incident in DynamoDB", table=TABLE_NAME, incident_id=incident_id, error=str(e))
        raise DynamoDBError(f"Failed to resolve incident: {e}")


def create_incident(incident: dict) -> IncidentResponse:
    try:
        logger.info("Creating incident in DynamoDB", 
                     incident_id=incident["id"],
                     service_name=incident["service_name"])

        item={
                "id": {"S": incident["id"]},
                "service_name": {"S": incident["service_name"]},
                "task_arn": {"S": incident["task_arn"]},
                "failure_reason": {"S": incident["failure_reason"]},
                "logs": {"S": incident["logs"]},
                "bedrock_summary": {"S": incident["bedrock_summary"]},
                "status": {"S": incident["status"]},
                "created_at": {"S": incident["created_at"]},
                "resolved_at": {"S": ""},
                "resolved_by": {"S": ""},
                "notes": {"S": ""}
            }

        # check if bedrock summary is empty, if so generate a summary
        if not item["bedrock_summary"]["S"]:
            logger.info("NO Bedrock summary found, generating now", incident_id=incident.id)
            summary = analyze_logs(incident["logs"])
            item["bedrock_summary"] = {"S": summary}

        dynamodb.put_item(TableName=TABLE_NAME, Item=item)

        logger.info("Incident created successfully", incident_id=incident.id)
        return incident_id
            
    except Exception as e:
        logger.error("Failed to create incident", 
                    incident_id=incident["id"], 
                    error=str(e))
        raise DynamoDBError(f"Failed to create incident: {e}")


