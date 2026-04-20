# ECS Task Watcher API Documentation

## Overview
The ECS Task Watcher is a microservice that monitors ECS failures and provides incident management capabilities. It integrates with AWS DynamoDB for persistence and AWS Bedrock for AI-powered incident summaries.

## Base URL
```
http://localhost:8000
```

## Interactive Documentation
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

---

## Endpoints

### Root Endpoint

#### `GET /docs`
Returns basic API information and documentation links.

**Response:**
```json
{
  "message": "ECS Task Watcher API",
  "docs": "/docs"
}
```

---

### Health Check

#### `GET /health`
Returns the health status of the service.

**Summary:** Health check  
**Description:** Returns the health status of the service

**Response:**
```json
{
  "status": "ok"
}
```

---

### Incidents

#### `GET /incidents`
List all ECS task failure incidents stored in DynamoDB.

**Summary:** List all incidents  
**Description:** Returns all ECS task failure incidents stored in DynamoDB

**Response:**
```json
[
  {
    "incident_id": "string",
    "service_name": "string",
    "cluster": "string",
    "reason": "string",
    "summary": "string",
    "resolved": false,
    "timestamp": "string"
  }
]
```

---

#### `GET /incidents/{incident_id}`
Get a specific incident with its Bedrock AI-generated plain English summary.

**Summary:** Get incident  
**Description:** Returns a single incident with its Bedrock plain English summary

**Parameters:**
- `incident_id` (path, required): The unique identifier of the incident

**Response:**
```json
{
  "incident_id": "string",
  "service_name": "string",
  "cluster": "string",
  "reason": "string",
  "summary": "string",
  "resolved": false,
  "timestamp": "string"
}
```

**Status Codes:**
- `200 OK` - Incident found
- `404 Not Found` - Incident does not exist

---

#### `POST /incidents/{incident_id}/resolve`
Mark an incident as resolved.

**Summary:** Resolve incident  
**Description:** Marks an incident as resolved

**Parameters:**
- `incident_id` (path, required): The unique identifier of the incident

**Response:**
```json
{
  "incident_id": "string",
  "status": "resolved",
  "timestamp": "string"
}
```

**Status Codes:**
- `200 OK` - Incident resolved successfully
- `404 Not Found` - Incident does not exist

---

### Services

#### `GET /services`
List all ECS services currently being monitored.

**Summary:** List watched services  
**Description:** Returns all ECS services currently being monitored

**Response:**
```json
[
  {
    "service_name": "string",
    "cluster": "string",
    "status": "ACTIVE",
    "task_count": 0,
    "monitored_since": "string"
  }
]
```

---

#### `GET /services/{service_name}/incidents`
Get all incidents for a specific ECS service.

**Summary:** Get service incidents  
**Description:** Returns all incidents for a specific ECS service

**Parameters:**
- `service_name` (path, required): The name of the ECS service

**Response:**
```json
[
  {
    "incident_id": "string",
    "service_name": "string",
    "cluster": "string",
    "reason": "string",
    "summary": "string",
    "resolved": false,
    "timestamp": "string"
  }
]
```

---

## Error Handling

All endpoints return error responses in the following format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

Common HTTP Status Codes:
- `200 OK` - Request successful
- `201 Created` - Resource created successfully
- `400 Bad Request` - Invalid request parameters
- `404 Not Found` - Resource not found
- `500 Internal Server Error` - Server error

---

## Authentication

Currently, no authentication is required. Consider implementing API keys or OAuth2 for production use.

---

## Rate Limiting

No rate limiting is currently implemented. Consider adding rate limiting for production deployments.

---

## Running the API

```bash
cd ecs-task-watcher
poetry install
poetry run python main.py
```

The API will be available at `http://localhost:8000`
