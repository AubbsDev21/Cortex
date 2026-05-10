import boto3
import os
from datetime import datetime
from boto3.dynamodb.types import TypeDeserializer
from ecs_task_watcher.analyzer import analyze_logs
from ecs_task_watcher.models.incident import IncidentResponse, ResolveRequest
from ecs_task_watcher.core.logger import Logger
from ecs_task_watcher.core.errors import DynamoDBError

logger = Logger(__name__)

region_name = os.environ.get("AWS_REGION", "us-east-1")
TABLE_NAME = os.environ.get("DYNAMODB_TABLE", "platform-sentinel-incidents")
dynamodb = boto3.client("dynamodb", region_name=region_name)

_deserializer = TypeDeserializer()

# deserializing the json data coming from dynamodb
def _deserialize(item: dict) -> dict:
    # strip dynamodb type wrappers e.g. {"S": "value"} -> "value"
    flat = {k: _deserializer.deserialize(v) for k, v in item.items()}
    # rename incident_id to id to match the IncidentResponse model
    flat["id"] = flat.pop("incident_id", flat.get("id"))
    # return the clean flat dict
    return flat
logger.info("Initializing DynamoDB client", table=TABLE_NAME, region=region_name)



def next_incident_id() -> str:
    # counts existing incidents and returns the next sequential id e.g. inc011
    response = dynamodb.scan(TableName=TABLE_NAME, Select="COUNT")
    count = response.get("Count", 0)
    return f"inc{count + 1:03d}"


def get_all_incidents(status: str = None, limit: int = 50, service_name: str = None) -> list[IncidentResponse]:

    try:
        logger.info("Scanning DynamoDB table", table=TABLE_NAME, status_filter=status, service_filter=service_name, limit=limit)
        # scan returns all items in no guaranteed order
        # response["Items"] -> [{"incident_id": {"S": "inc005"}, ...}, {"incident_id": {"S": "inc001"}, ...}]
        response =  dynamodb.scan(TableName=TABLE_NAME)
        incidents = response["Items"]

        # filter incidents in memory since dynamodb scan does not support conditional queries on non-key fields
        # incidents filtered by status="open" -> only items where incidents["status"]["S"] == "open"
        if status:
            incidents = [i for i in incidents if i["status"]["S"] == status]

        if service_name:
            incidents = [i for i in incidents if i["service_name"]["S"] == service_name]

        # lambda is a one line function used as the sort key to tell sort() which field to compare
        # sort incidents newest first so the limit always cuts off the oldest not random items
        # incidents before -> [inc005, inc001, inc009] after -> [inc009, inc005, inc001]
        incidents.sort(key=lambda i: i["created_at"]["S"], reverse=True)
        logger.info("Successfully fetched incidents", table=TABLE_NAME, count=len(incidents))
        # _deserialize strips dynamodb type wrappers then slice incidents to limit
        # incidents[0] before -> {"incident_id": {"S": "inc011"}} after -> {"incident_id": "inc011"}
        return [_deserialize(i) for i in incidents[:limit]]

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
        item = response.get("Item")
        return _deserialize(item) if item else None

        # if no bedrock summary yet generate one now

    except Exception as e:
        logger.error("Failed to fetch incident from DynamoDB", table=TABLE_NAME, incident_id=incident_id, error=str(e))
        raise DynamoDBError(f"Failed to fetch incident: {e}")

def resolve_incident(incident_id: str, body):
    try:
        logger.info("Resolving incident in DynamoDB", table=TABLE_NAME, incident_id=incident_id, resolved_by=body.resolved_by)
        dynamodb.update_item(
            TableName=TABLE_NAME,
            Key={"incident_id": {"S": incident_id}},
            UpdateExpression="SET failure_reason = :failure_reason, #s = :status, resolved_by = :resolved_by, notes = :notes",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":failure_reason": {"S": body.failure_reason},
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
                "incident_id": {"S": incident["id"]},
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

        # if no bedrock summary yet generate one now
        if not item["bedrock_summary"]["S"]:
            logger.info("NO Bedrock summary found, generating now", incident_id=incident["id"])
            summary = analyze_logs(incident["logs"])
            item["bedrock_summary"] = {"S": summary}

        dynamodb.put_item(TableName=TABLE_NAME, Item=item)

        logger.info("Incident created successfully", incident_id=incident["id"])
        return incident["id"]
            
    except Exception as e:
        logger.error("Failed to create incident", 
                    incident_id=incident["id"], 
                    error=str(e))
        raise DynamoDBError(f"Failed to create incident: {e}")


