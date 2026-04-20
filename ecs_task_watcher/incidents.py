import boto3
from datetime import datetime
from ecs_task_watcher.core.logger import Logger as logger
from ecs_task_watcher.config import settings
from ecs_task_watcher.models.incident import Incident, IncidentStatus, ResolveRequest

client = boto3.client("dynamodb", region_name=settings.aws_region)
TABLE_NAME = settings.dynamodb_table
logger.info("Initializing DynamoDB client", table=TABLE_NAME, region=settings.aws_region)



def get_all_incidents(status: str = None, limit: int = 50, service_name: str = None) -> list[Incident]:

    try:
      response =  client.scan(TableName=TABLE_NAME)
      incidents = response["Items"]

      if status:
        incidents = [i for i in incidents if i["status"]["S"] == status]

      if service_name:
        incidents = [i for i in incidents if i["service_name"]["S"] == service_name]
 
      return incident[:limit]

    except Exception as e:
        print(f"Error fetching incidents: {e}")
    return []

def get_incident(incident_id: str):
    try:
        response = client.get_item(
            TableName=TABLE_NAME,
            Key={"id": {"S": incident_id}}
        )
    return response.get("Item")

    except Exception as e:
        print(f"Error fetching incident {incident_id}: {e}")
        return None

def resolve_incident(incident_id: str, body):
    try:
        client.update_item(
            TableName=TABLE_NAME,
            Key={"id": {"S": incident_id}},
            UpdateExpression="SET #s = :status, resolved_by = :resolved_by, notes = :notes",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":status": {"S": "resolved"},
                ":resolved_by": {"S": body.resolved_by},
                ":notes": {"S": body.notes or ""}
            }
        )
    return {"message": f"Incident {incident_id} resolved"}

    except Exception as e:
        print(f"Error resolving incident {incident_id}: {e}")
        return None