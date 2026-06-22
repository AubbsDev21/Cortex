
import os
import time
import boto3
import uvicorn


from contextlib import asynccontextmanager
from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.exceptions import RequestValidationError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.middleware.sessions import SessionMiddleware
from ecs_task_watcher.models.incident import ResolveRequest, IncidentResponse
from ecs_task_watcher.incidents import get_all_incidents, get_incident, resolve_incident
from ecs_task_watcher.watcher import process_task_failure
from ecs_task_watcher.models.watcher import ECSTaskEvent
from ecs_task_watcher.core.logger import Logger
from ecs_task_watcher.security.github_auth_helper import (
    build_oauth_url,
    get_github_auth_url,
    request_device_code,
    poll_device_token,
    exchange_code_for_token,
    fetch_github_user,
    create_cortex_jwt,
    verify_cortex_jwt,
    validate_github_config,
    is_authorized,
    JWT_SECRET_KEY,
)


logger = Logger(__name__)

# 10 calls per minute per client IP — not user-configurable
limiter = Limiter(key_func=get_remote_address)

# per-task-ARN cooldown: 5 minutes between re-processing the same ARN
_arn_last_seen: dict[str, float] = {}
_ARN_COOLDOWN = 300  # seconds


# ============================================================================
# Lifespan — runs before server accepts any traffic
# ============================================================================
 
@asynccontextmanager
async def lifespan(app):
    # validate GitHub config — detects org vs personal account automatically
    # so logins work correctly from the first request
    await validate_github_config()
    yield


#TODO: Adding Promethues
# Adding api security HTTP bearer auth
# ============================================================================
# Create FastAPI App
# ============================================================================
app = FastAPI(
    title="ECS Task Watcher",
    description="Monitor and notify on ECS task failures",
    version="0.1.0",
    lifespan=lifespan,

)
# ==========================================================================
# Setuping up a rate limter in app + middleware for session management (used for GitHub OAuth state)
# generating 
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(SessionMiddleware, secret_key=JWT_SECRET_KEY)

# ============================================================================
# Global Exceptions
# ============================================================================
@app.exception_handler(RequestValidationError)
def validation_error_handler(request, exc):
    logger.error("Invalid request payload", error=str(exc))
    return JSONResponse(
        status_code=422,
        content={"error": "Invalid request payload", "details": str(exc)}
    )

@app.exception_handler(Exception)
def global_error_handler(request, exc):
    logger.error("Unhandled exception", error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"}
    )


# ============================================================================
# Routes for Health Check endponits
# ============================================================================
# simple liveness check, returns ok if the process is running
@app.get("/health", summary="Health check", description="Returns the health status of the service")
def health():
    return {"status": "ok"}

# readiness check, validates dependencies before the container accepts traffic
@app.get("/ready", summary="Readiness check", description="Checks dependencies before accepting traffic")
def ready():
    checks = {}

    # check dynamodb is reachable and the table exists
    try:
        client = boto3.client("dynamodb", region_name=os.environ.get("AWS_REGION", "us-east-1"))
        client.describe_table(TableName=os.environ.get("DYNAMODB_TABLE", "platform-sentinel-incidents"))
        checks["dynamodb"] = "ok"
    except Exception:
        checks["dynamodb"] = "unavailable"

    # check the anthropic api key is configured and has the right format
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if api_key and api_key.startswith("sk-ant-"):
        checks["anthropic"] = "ok"
    else:
        checks["anthropic"] = "not configured"

    failed = [k for k, v in checks.items() if v != "ok"]
    if failed:
        logger.warning("Readiness check failed", failed=failed)
        return JSONResponse(status_code=503, content={"status": "not ready", "checks": checks})

    return {"status": "ready", "checks": checks}


# ============================================================================
# Routes: GitHub OIDC Authentication
# ============================================================================
@app.get("/auth/login", summary="Start GitHub OAuth login", description="Redirects the user's browser to GitHub to authenticate. The CLI opens this URL.")
async def github_login(request: Request):
    # Authlib creates the client and generates state + PKCE internally
    client = build_oauth_url()
    url, state, code_verifier = await get_github_auth_url(client)

    # Stores state + PKCE verifier in session for callback verification
    request.session["oauth_state"] = state
    request.session["oauth_code_verifier"] = code_verifier
    
    logger.info("Redirecting to GitHub for authentication")
    # Sending the users browser to GitHub to complete the login and authorization process
    return RedirectResponse(url)

@app.get("/auth/callback", summary="GitHub OAuth callback", description="GitHub redirects here after login. Validates org membership and returns a signed Cortex JWT.")
async def github_callback(request: Request):
    # Retrieves state + PKCE verifier from session to validate the callback
    state = request.session.get("oauth_state")
    code_verifier = request.session.get("oauth_code_verifier")
    code = request.query_params.get("code")
    returned_state = request.query_params.get("state")
    
    if not state or not code_verifier:
        logger.error("OAuth state or code verifier missing from session")
        raise HTTPException(status_code=400, detail="Missing OAuth session. Please log in again.")

    # validate CSRF state — must match what was stored at login
    if returned_state != state:
        logger.error("OAuth state mismatch — possible CSRF attack")
        raise HTTPException(status_code=400, detail="State mismatch. Please log in again.")
    
    # plain httpx POST to GitHub — code and code_verifier already in hand
    access_token = await exchange_code_for_token(code, code_verifier)
    
    # fetch the user's GitHub profile
    user = await fetch_github_user(access_token)
 
    # authorization gate — user must be a member of the required GitHub org
    authorized  = await is_authorized(access_token, user["login"])
    if not authorized:
        logger.warning("Unauthorized GitHub login attempt", github_login=user["login"])
        raise HTTPException(
            status_code=403,
            detail=f"Access denied. You are not authorized to use this Cortex instance.",
        )

    # issue a signed Cortex JWT
    cortex_token = create_cortex_jwt(user)
    logger.info("GitHub OAuth login successful", github_login=user["login"])
 
    # clear OAuth session data — no longer needed
    request.session.pop("oauth_state", None)
    request.session.pop("oauth_code_verifier", None)
 
    return {
        "access_token": cortex_token,
        "token_type": "bearer",
        "expires_in": int(os.getenv("JWT_EXPIRE_MINUTES", "60")) * 60,
        "github_login": user["login"],
    }

@app.get("/auth/device/poll", summary="Poll GitHub Device Flow")
async def auth_device_poll(device_code: str = Query(...)):
    result = await poll_device_token(device_code)
    if result["status"] == "approved":
        logger.info("GitHub device flow login successful", github_login=result.get("github_login"))
    return result


@app.get("/auth/me", summary="Get current user", description="Returns the currently authenticated user's identity. Requires Authorization: Bearer <token>.")
async def auth_me(request: Request):
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token.")
 
    payload = verify_cortex_jwt(auth_header.removeprefix("Bearer "))
    return {
        "github_login": payload.get("github_login"),
        "github_email": payload.get("github_email"),
        "github_org":   payload.get("github_org"),
    }

@app.get("/auth/device", summary="Start GitHub Device Flow")
async def auth_device():
    data = await request_device_code()
    logger.info("GitHub device Flow initiated...")
    return {
        "user_code":        data["user_code"],
        "verification_uri": data["verification_uri"],
        "expires_in":       data["expires_in"],
        "interval":         data["interval"],
        "device_code":      data["device_code"],
    }


# ============================================================================
# Routes for service endponits
# ============================================================================

# receives ecs task failure events from eventbridge and creates an incident
@app.post("/events/task-failure", summary="Receive events from EventBridge for task failure", description="Receives ECS task state change events from EventBridge. In production this endpoint is triggered automatically by an EventBridge rule when an ECS task fails.")
@limiter.limit("10/minute")
def post_logs(request: Request, event: ECSTaskEvent):
    now = time.monotonic()
    last = _arn_last_seen.get(event.taskArn)
    if last is not None and (now - last) < _ARN_COOLDOWN:
        remaining = int(_ARN_COOLDOWN - (now - last))
        raise HTTPException(
            status_code=429,
            detail={"error": "Task ARN already processed recently", "retry_after_seconds": remaining}
        )
    _arn_last_seen[event.taskArn] = now

    logger.info("EventBridge event received", task_arn=event.taskArn)
    incident_id = process_task_failure(event)
    return {"message": "Incident created", "incident_id": incident_id}

# returns all incidents, supports filtering by status, service name, and limit
@app.get("/incidents", response_model=list[IncidentResponse], summary="List all incidents", description="Returns all ECS task failure incidents stored in DynamoDB")
def list_incidents(
    status: str | None = Query(None, description="Filter by status"),
    limit: int = Query(50, description="Max number of incidents to return"),
    service_name: str | None = Query(None, description="Filter by service name")
    ):
    return get_all_incidents(status=status, limit=limit, service_name=service_name)

# returns a single incident by id including the bedrock ai summary
@app.get("/incidents/{incident_id}", response_model=IncidentResponse, summary="Get incident", description="Returns a single incident with its Bedrock plain English summary")
def get_one_incident(incident_id: str):
    incident = get_incident(incident_id)
    if not incident:
        logger.warning("Incident not found", incident_id=incident_id)
        raise HTTPException(
            status_code=404,
            detail={"error": "Incident not found", "incident_id": incident_id}
        )
    return incident

# resolves an incident, blocks if already resolved to prevent duplicate updates
@app.post("/incidents/{incident_id}/resolve", summary="Resolve incident", description="Marks an incident as resolved")
def resolve(incident_id: str, body: ResolveRequest):
    # fetch first so we can block if already resolved before attempting the update
    incident = get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail={"error": "Incident not found", "incident_id": incident_id})
    if incident["status"] == "resolved":
        raise HTTPException(status_code=409, detail={"error": "Incident already resolved", "incident_id": incident_id})
    result = resolve_incident(incident_id, body)
    logger.info("Incident resolved successfully", incident_id=incident_id)
    return result


# =============================================================================
# Future endpoints
# =============================================================================
# @app.get("/services", summary="List watched services", description="Returns all ECS services currently being monitored")
# def list_services():
#     return get_watched_services()

# @app.get("/services/{service_name}/incidents", summary="Get service incidents", description="Returns all incidents for a specific ECS service")
# def service_incidents(service_name: str):
#     return get_service_incidents(service_name)




     
# ============================================================================
# Main Entry Point
# ============================================================================
def serve():
    uvicorn.run(
        "ecs_task_watcher.main:app",
        host="0.0.0.0",
        port=8080,
        workers=2,
        access_log=False,
    )

if __name__ == "__main__":
    serve()